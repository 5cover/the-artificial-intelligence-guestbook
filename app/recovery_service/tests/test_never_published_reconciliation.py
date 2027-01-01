from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

import pytest
from django.db import transaction

from core.models import Account, Revision, Testimony
from privacy_service.models import EditionGate
from recovery_service.journal import RecoveryRecord
from recovery_service.models import RecoveryCase
from recovery_service.restore import (
    replay_completed_testimony_withdrawals,
    require_resolved_recovery_cases,
    stage_never_published_erasures,
)

pytestmark = pytest.mark.django_db(transaction=True)


def private_record(testimony: Testimony, revision: Revision) -> RecoveryRecord:
    assert testimony.account_id is not None
    return RecoveryRecord(
        UUID(int=1),
        "erasure",
        "prepared",
        1,
        testimony.pk,
        revision.pk,
        account_id=testimony.account_id,
        scope="never-published",
        effective_at=datetime.now(UTC).isoformat(),
    )


def submission(email: str) -> tuple[Testimony, Revision]:
    account = Account.objects.create(email=email)
    testimony = Testimony.objects.create(account=account, state="submitted")
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        body="private text",
        submitted_at=datetime.now(UTC),
    )
    return testimony, revision


def test_matching_locators_create_open_case_without_erasing_any_submission() -> None:
    old, revision = submission("old@example.org")
    later, later_revision = submission("later@example.org")
    prepared = private_record(old, revision)
    committed = replace(prepared, stage="committed")
    inventory = [prepared, committed]
    assert stage_never_published_erasures(inventory) == {
        str(prepared.operation_id): "matching-locators"
    }
    assert stage_never_published_erasures(inventory) == {
        str(prepared.operation_id): "matching-locators"
    }
    assert RecoveryCase.objects.count() == 1
    assert Revision.objects.get(pk=revision.pk).body == "private text"
    assert Revision.objects.get(pk=later_revision.pk).body == "private text"
    assert Testimony.objects.filter(pk=later.pk, state="submitted").exists()
    assert not Testimony.objects.filter(state="withdrawn").exists()
    with pytest.raises(ValueError, match="unresolved"):
        require_resolved_recovery_cases()


def test_missing_or_mismatched_target_still_creates_unresolved_case() -> None:
    testimony, revision = submission("old@example.org")
    prepared = private_record(testimony, revision)
    assert testimony.account_id is not None
    missing = replace(
        prepared, operation_id=UUID(int=2), order=2, testimony_id=testimony.pk + 100
    )
    mismatch = replace(
        prepared,
        operation_id=UUID(int=3),
        order=3,
        account_id=testimony.account_id + 100,
    )
    inventory = [
        missing,
        replace(missing, stage="committed"),
        mismatch,
        replace(mismatch, stage="committed"),
    ]
    assert stage_never_published_erasures(inventory) == {
        str(missing.operation_id): "missing",
        str(mismatch.operation_id): "mismatch",
    }
    assert RecoveryCase.objects.filter(resolved_at__isnull=True).count() == 2
    assert Revision.objects.get(pk=revision.pk).body == "private text"


def test_held_target_is_left_intact_for_manual_reconciliation() -> None:
    from core.models import ModerationRecord

    testimony, revision = submission("old@example.org")
    hold = ModerationRecord.objects.create(
        testimony=testimony,
        decision="quarantine",
        actor="moderator",
        decided_at=datetime.now(UTC),
    )
    testimony.active_legal_hold = hold
    testimony.save(update_fields=["active_legal_hold"])
    prepared = private_record(testimony, revision)
    assert stage_never_published_erasures(
        [prepared, replace(prepared, stage="committed")]
    ) == {str(prepared.operation_id): "held"}
    assert Revision.objects.get(pk=revision.pk).body == "private text"
    assert RecoveryCase.objects.get().resolved_at is None


def test_private_erasure_requires_complete_exact_nonpublic_target() -> None:
    testimony, revision = submission("old@example.org")
    prepared = private_record(testimony, revision)
    for fields in (
        {"account_id": None},
        {"revision_id": None},
        {"public_id": 1},
        {"request_id": 1},
        {"effective_at": None},
    ):
        with pytest.raises(ValueError, match="exact private target"):
            replace(prepared, **fields)


def test_private_erasure_round_trips_through_the_existing_log() -> None:
    from io import BytesIO
    from typing import cast

    import pyrage  # type: ignore[import-untyped]

    from recovery_service.journal import append_record, load_record
    from recovery_service.tests.test_journal import KEY, Writer

    testimony, revision = submission("old@example.org")
    prepared = private_record(testimony, revision)
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    receipt = append_record(
        writer, "bucket", str(identity.to_public()), prepared, datetime.now(UTC), KEY
    )

    class Reader:
        def get_object(self, **_kwargs: object) -> dict[str, object]:
            return {"Body": BytesIO(cast(bytes, writer.calls[0]["Body"]))}

    assert load_record(Reader(), "bucket", receipt, str(identity), KEY) == prepared


def test_prepared_only_and_conflicting_case_roll_back_all_cases() -> None:
    testimony, revision = submission("old@example.org")
    first = private_record(testimony, revision)
    second = replace(first, operation_id=UUID(int=2), order=2)
    with pytest.raises(ValueError, match="ambiguous"):
        stage_never_published_erasures(
            [first, replace(first, stage="committed"), second]
        )
    assert not RecoveryCase.objects.exists()
    RecoveryCase.objects.create(
        operation_id=second.operation_id, order=99, scope="other"
    )
    with pytest.raises(ValueError, match="conflicts"):
        stage_never_published_erasures(
            [
                first,
                replace(first, stage="committed"),
                second,
                replace(second, stage="committed"),
            ]
        )
    assert RecoveryCase.objects.count() == 1
    assert not RecoveryCase.objects.filter(operation_id=first.operation_id).exists()
    assert Revision.objects.get(pk=revision.pk).body == "private text"


def test_published_replay_rejects_mixed_inventory_with_private_erasure() -> None:
    EditionGate.objects.create(pk=1)
    testimony, revision = submission("old@example.org")
    private = private_record(testimony, revision)
    reservation = RecoveryRecord(
        UUID(int=2), "reservation", "prepared", 2, 100, 101, public_id=1
    )
    inventory = [private, replace(private, stage="committed"), reservation]
    with pytest.raises(ValueError, match="unsupported erasure scope"):
        replay_completed_testimony_withdrawals(inventory)
    assert Revision.objects.get(pk=revision.pk).body == "private text"
    assert not Testimony.objects.filter(state="withdrawn").exists()


def test_rollback_of_staged_cases_preserves_restored_rows() -> None:
    testimony, revision = submission("old@example.org")
    prepared = private_record(testimony, revision)
    with pytest.raises(RuntimeError), transaction.atomic():
        stage_never_published_erasures([prepared, replace(prepared, stage="committed")])
        raise RuntimeError("rollback")
    assert not RecoveryCase.objects.exists()
    assert Revision.objects.get(pk=revision.pk).body == "private text"
