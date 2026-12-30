from datetime import UTC, datetime
from uuid import UUID

import pyrage  # type: ignore[import-untyped]
import pytest
from django.db import connection, transaction

from recovery_service.journal import RecoveryRecord
from recovery_service.reservations import PublicationReservations
from recovery_service.restore import restore_allocation_floors
from recovery_service.tests.test_journal import KEY, Writer

pytestmark = pytest.mark.django_db(transaction=True)


def test_revision_floor_survives_outer_transaction_rollback() -> None:
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    reservations = PublicationReservations(
        writer, "bucket", str(identity.to_public()), KEY
    )
    with pytest.raises(RuntimeError, match="rollback"):
        with transaction.atomic():
            first = reservations.reserve_revision(991991, 21, 0)
            raise RuntimeError("rollback")
    with transaction.atomic():
        second = reservations.reserve_revision(991991, 22, 0)
    assert second == first + 1
    assert len(writer.calls) == 2


def test_restore_raises_floors_before_new_reservations() -> None:
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    reservations = PublicationReservations(
        writer, "bucket", str(identity.to_public()), KEY
    )
    records = [
        RecoveryRecord(
            UUID(int=1), "reservation", "prepared", 50000, 991992, 21, public_id=40000
        ),
        RecoveryRecord(
            UUID(int=2), "reservation", "prepared", 50001, 991992, 22, revision_number=7
        ),
    ]
    restore_allocation_floors(records)
    with transaction.atomic():
        assert int(reservations.reserve_public_id(991992, 23)) > 40000
        assert reservations.reserve_revision(991992, 23, 2) == 8
    with connection.cursor() as cursor:
        cursor.execute("select last_value from recovery_journal_order_seq")
        row = cursor.fetchone()
        assert row is not None and row[0] > 50001


def test_restore_blocks_only_exact_parental_editions() -> None:
    from dataclasses import replace

    from privacy_service.models import EditionGate, EditionRelease
    from recovery_service.restore import restore_parental_edition_restrictions

    EditionGate.objects.get_or_create(pk=1)
    affected = EditionRelease.objects.create(edition_id="2027.0", state="published")
    later = EditionRelease.objects.create(edition_id="2027.1", state="published")
    prepared = RecoveryRecord(
        UUID(int=3),
        "restriction",
        "prepared",
        51000,
        991993,
        scope="parental-editions-only",
        request_id=5,
        edition_ids=("2027.0",),
    )
    evidence = [prepared, replace(prepared, stage="committed")]
    assert restore_parental_edition_restrictions(evidence) == {"2027.0"}
    assert restore_parental_edition_restrictions(evidence) == {"2027.0"}
    affected.refresh_from_db()
    later.refresh_from_db()
    assert affected.state == "blocked"
    assert later.state == "published"


def test_restore_refuses_missing_edition_registry_row() -> None:
    from dataclasses import replace

    from privacy_service.models import EditionGate, EditionRelease
    from recovery_service.restore import restore_parental_edition_restrictions

    EditionGate.objects.get_or_create(pk=1)
    release = EditionRelease.objects.create(edition_id="2027.0", state="published")
    prepared = RecoveryRecord(
        UUID(int=4),
        "restriction",
        "prepared",
        51000,
        991994,
        scope="parental-editions-only",
        request_id=6,
        edition_ids=("2027.0", "2027.1"),
    )
    with pytest.raises(ValueError, match="absent from restored registry"):
        restore_parental_edition_restrictions(
            [prepared, replace(prepared, stage="committed")]
        )
    release.refresh_from_db()
    assert release.state == "published"


def test_restore_advances_each_recorded_internal_identity_sequence() -> None:
    record = RecoveryRecord(
        UUID(int=5),
        "reservation",
        "prepared",
        60000,
        70001,
        revision_id=70002,
        account_id=70003,
        public_id=1,
        scope="account",
        request_id=70004,
    )
    restore_allocation_floors([record])
    with connection.cursor() as cursor:
        for table, floor in (
            ("core_testimony", 70001),
            ("core_revision", 70002),
            ("core_account", 70003),
            ("privacy_service_withdrawalrequest", 70004),
        ):
            cursor.execute("select nextval(pg_get_serial_sequence(%s, 'id'))", [table])
            row = cursor.fetchone()
            assert row is not None and row[0] > floor


def test_uncertain_testimony_restriction_contains_only_recorded_baseline() -> None:
    from core.models import Account, Revision, Testimony
    from privacy_service.models import EditionGate, EditionRelease, WithdrawalRequest
    from recovery_service.models import RecoveryCase
    from recovery_service.restore import contain_recovered_restrictions

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="recovery-target@example.org")
    testimony = Testimony.objects.create(
        account=account, state="published", public_id="22"
    )
    revision = Revision.objects.create(
        testimony=testimony, sequence=1, submitted_at=datetime.now(UTC)
    )
    testimony.archived_revision = revision
    testimony.save(update_fields=["archived_revision"])
    edition = EditionRelease.objects.create(edition_id="2027.0", state="published")
    later = EditionRelease.objects.create(edition_id="2027.1", state="published")
    restriction = RecoveryRecord(
        UUID(int=6),
        "restriction",
        "prepared",
        1,
        testimony.pk,
        revision.pk,
        request_id=71,
        edition_ids=("2027.0",),
    )
    assert contain_recovered_restrictions([restriction]) == set()
    assert contain_recovered_restrictions([restriction]) == set()
    testimony.refresh_from_db()
    edition.refresh_from_db()
    later.refresh_from_db()
    case = RecoveryCase.objects.get(operation_id=restriction.operation_id)
    assert testimony.contributor_hiding == "manual"
    assert edition.state == "blocked" and later.state == "published"
    assert not case.committed_evidence and case.resolved_at is None
    assert case.installed_hiding and WithdrawalRequest.objects.count() == 0


def test_account_only_restriction_contains_restored_account_and_testimony() -> None:
    from core.models import Account, Revision, Testimony
    from privacy_service.models import EditionGate
    from recovery_service.models import RecoveryCase
    from recovery_service.restore import contain_recovered_restrictions

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="recovery-account@example.org")
    testimony = Testimony.objects.create(
        account=account, state="published", public_id="24"
    )
    revision = Revision.objects.create(
        testimony=testimony, sequence=1, submitted_at=datetime.now(UTC)
    )
    testimony.archived_revision = revision
    testimony.save(update_fields=["archived_revision"])
    restriction = RecoveryRecord(
        UUID(int=7),
        "restriction",
        "prepared",
        1,
        None,
        account_id=account.pk,
        scope="account",
        request_id=72,
    )
    contain_recovered_restrictions([restriction])
    account.refresh_from_db()
    testimony.refresh_from_db()
    case = RecoveryCase.objects.get(operation_id=restriction.operation_id)
    assert account.restricted and testimony.contributor_hiding == "manual"
    assert case.installed_account_restriction and case.installed_hiding
    assert case.resolved_at is None and not case.committed_evidence


def test_old_baseline_restriction_does_not_hide_replacement() -> None:
    from core.models import Account, Revision, Testimony
    from privacy_service.models import EditionGate
    from recovery_service.models import RecoveryCase
    from recovery_service.restore import contain_recovered_restrictions

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="replacement@example.org")
    testimony = Testimony.objects.create(
        account=account, state="published", public_id="25"
    )
    old = Revision.objects.create(
        testimony=testimony, sequence=1, submitted_at=datetime.now(UTC)
    )
    replacement = Revision.objects.create(
        testimony=testimony, sequence=2, submitted_at=datetime.now(UTC)
    )
    testimony.archived_revision = replacement
    testimony.save(update_fields=["archived_revision"])
    restriction = RecoveryRecord(
        UUID(int=8), "restriction", "prepared", 1, testimony.pk, old.pk
    )
    contain_recovered_restrictions([restriction])
    testimony.refresh_from_db()
    assert testimony.contributor_hiding is None
    assert (
        RecoveryCase.objects.get(operation_id=restriction.operation_id).resolved_at
        is None
    )


def test_unresolved_case_prevents_reopening() -> None:
    from privacy_service.models import EditionGate
    from recovery_service.restore import (
        contain_recovered_restrictions,
        require_resolved_recovery_cases,
    )

    EditionGate.objects.get_or_create(pk=1)
    record = RecoveryRecord(UUID(int=9), "restriction", "prepared", 1, 987654, 987655)
    contain_recovered_restrictions([record])
    with pytest.raises(ValueError, match="prevent reopening"):
        require_resolved_recovery_cases()
