"""Capture a private edition candidate from a consistent database snapshot."""

from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Any

from django.db import connection, transaction
from django.utils import timezone

from core.models import Testimony
from privacy_service.models import (
    EditionGate,
    EditionMembership,
    EditionRelease,
)

from .projection import public_record
from .records import FrozenRecords, validate_snapshot


class CaptureRefused(Exception):
    """The selected edition cannot be captured safely."""


def _withdrawals() -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    withdrawn = Testimony.objects.filter(
        state="withdrawn", public_id__isnull=False
    ).order_by("public_id")
    for item in withdrawn:
        editions = sorted(
            set(
                EditionMembership.objects.filter(
                    testimony=item,
                    release__state__in=["published", "blocked", "superseded"],
                ).values_list("release__edition_id", flat=True)
            )
        )
        if editions:
            result.append({"public_id": item.public_id, "editions": editions})
    return result


def capture_edition(
    edition_id: str,
    schema_dir: Path,
    context: tuple[dict[str, Any], ...] = (),
    references: tuple[dict[str, Any], ...] = (),
) -> int:
    """Freeze eligible records and membership as one private candidate.

    The shared public projection selects only permitted fields from the selected
    revision. The caller must provide authorized frozen context and references;
    schema validation cannot establish their provenance.

    Capture owns two independent outer transactions. The first is a read-only
    repeatable-read snapshot. The second takes the existing edition gate and
    rechecks every selected public ID and exact revision before persisting the
    candidate and membership. A selected record, its consent path, or the
    withdrawal list changing between transactions refuses the entire handoff;
    callers may start a new capture. The statement timestamp is recorded with
    the MVCC snapshot but is not proof of an exact wall-clock snapshot instant.

    Until all eligibility writers use the replacement coordination protocol,
    they must continue to hold the existing gate through commit. The result is
    not permission to serve a package or evidence of a signature.
    """
    try:
        year = int(edition_id[:4])
        cutoff = datetime.combine(date(year, 12, 31), time.max, tzinfo=UTC)
    except (ValueError, OverflowError) as error:
        raise CaptureRefused("invalid edition year") from error
    if timezone.now() <= cutoff:
        raise CaptureRefused("edition cutoff has not passed")
    with transaction.atomic(durable=True):
        with connection.cursor() as cursor:
            cursor.execute("set transaction isolation level repeatable read read only")
            cursor.execute("select pg_current_snapshot(), statement_timestamp()")
            snapshot_row = cursor.fetchone()
            assert snapshot_row is not None
            snapshot_at = snapshot_row[1]
        with connection.cursor() as cursor:
            cursor.execute("select public_id from archive_public_testimony")
            eligible_ids = [row[0] for row in cursor.fetchall()]
        eligible = list(
            Testimony.objects.filter(
                public_id__in=eligible_ids, received_at__lte=cutoff
            )
            .select_related("archived_revision", "archived_revision__consent")
            .order_by("pk")
        )
        records = tuple(public_record(item, edition_id) for item in eligible)
        withdrawals = _withdrawals()
        snapshot = FrozenRecords(
            edition_id=edition_id,
            testimonies=records,
            withdrawals={
                "format_version": 0,
                "generated_on": snapshot_at.astimezone(UTC).date().isoformat(),
                "withdrawals": withdrawals,
            },
            context=context,
            references=references,
        )
        validate_snapshot(snapshot, schema_dir)
        membership: list[tuple[int, int, str, str]] = []
        for testimony, record in zip(eligible, records, strict=True):
            if record["public_id"] != testimony.public_id:
                raise CaptureRefused("projected testimony does not match membership")
            assert testimony.public_id is not None
            revision = testimony.archived_revision
            if (
                revision is None
                or revision.state != "approved"
                or revision.body is None
            ):
                raise CaptureRefused(
                    "selected revision is not a retained approved baseline"
                )
            membership.append(
                (
                    testimony.pk,
                    revision.pk,
                    testimony.public_id,
                    "parental"
                    if revision.consent.declared_age_band == "under-16"
                    else "self",
                )
            )

    with transaction.atomic(durable=True):
        EditionGate.objects.select_for_update().get(pk=1)
        expected = {
            testimony_id: (public_id, revision_id, consent_path)
            for testimony_id, revision_id, public_id, consent_path in membership
        }
        current = {
            testimony_id: (
                public_id,
                revision_id,
                "parental" if age_band == "under-16" else "self",
            )
            for testimony_id, public_id, revision_id, age_band in Testimony.objects.filter(
                pk__in=expected
            ).values_list(
                "pk",
                "public_id",
                "archived_revision_id",
                "archived_revision__consent__declared_age_band",
            )
        }
        public_ids = {public_id for _, _, public_id, _ in membership}
        with connection.cursor() as cursor:
            cursor.execute(
                "select public_id from archive_public_testimony where public_id = any(%s)",
                [list(public_ids)],
            )
            eligible_now = {row[0] for row in cursor.fetchall()}
        if (
            current != expected
            or eligible_now != public_ids
            or _withdrawals() != withdrawals
        ):
            raise CaptureRefused("selected testimony changed before membership handoff")
        release = EditionRelease.objects.create(
            edition_id=edition_id,
            state="candidate",
            frozen_snapshot={
                "edition_id": edition_id,
                "snapshot_at": snapshot_at.isoformat(),
                "testimonies": list(records),
                "withdrawals": snapshot.withdrawals,
                "context": list(context),
                "references": list(references),
            },
        )
        for testimony_id, revision_id, _, consent_path in membership:
            EditionMembership.objects.create(
                release=release,
                testimony_id=testimony_id,
                revision_id=revision_id,
                consent_path=consent_path,
            )
        return int(release.pk)
