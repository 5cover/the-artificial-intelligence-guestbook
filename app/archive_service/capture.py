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

    Capture requires a fresh outer transaction and the shared edition gate. Every
    operation that changes eligibility, a selected revision, or its publishable
    payload must hold that same gate until its database transaction commits. The
    gate therefore keeps the source selection stable across the reads below.

    Use read committed: if a protective operation holds the gate first, a capture
    waiting for it must see its committed changes in subsequent reads. A repeatable
    read snapshot taken while waiting could instead predate that protection. Duplicate
    IDs or validation failures abort the whole capture, including membership. The
    result is not permission to serve a package or evidence of a signature.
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
            cursor.execute("set transaction isolation level read committed")
        EditionGate.objects.select_for_update().get(pk=1)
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
        withdrawn = Testimony.objects.filter(
            state="withdrawn", public_id__isnull=False
        ).order_by("public_id")
        withdrawals = []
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
                withdrawals.append({"public_id": item.public_id, "editions": editions})
        snapshot = FrozenRecords(
            edition_id=edition_id,
            testimonies=records,
            withdrawals={
                "format_version": 0,
                "generated_on": timezone.now().date().isoformat(),
                "withdrawals": withdrawals,
            },
            context=context,
            references=references,
        )
        validate_snapshot(snapshot, schema_dir)
        for testimony, record in zip(eligible, records, strict=True):
            if record["public_id"] != testimony.public_id:
                raise CaptureRefused("projected testimony does not match membership")
            revision = testimony.archived_revision
            if (
                revision is None
                or revision.state != "approved"
                or revision.body is None
            ):
                raise CaptureRefused(
                    "selected revision is not a retained approved baseline"
                )
        release = EditionRelease.objects.create(
            edition_id=edition_id,
            state="candidate",
            frozen_snapshot={
                "edition_id": edition_id,
                "testimonies": list(records),
                "withdrawals": snapshot.withdrawals,
                "context": list(context),
                "references": list(references),
            },
        )
        for testimony in eligible:
            revision = testimony.archived_revision
            assert revision is not None
            EditionMembership.objects.create(
                release=release,
                testimony=testimony,
                revision=revision,
                consent_path="parental"
                if revision.consent.declared_age_band == "under-16"
                else "self",
            )
        return int(release.pk)
