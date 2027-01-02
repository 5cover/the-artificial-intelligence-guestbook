import json
from datetime import UTC, datetime, timedelta, timezone
from typing import cast

import pyrage  # type: ignore[import-untyped]
import pytest
from django.db import transaction

from core.models import Account, Revision, Testimony
from privacy_service.models import EditionGate, WithdrawalRequest
from recovery_service.erasures import erase_published_with_journal
from recovery_service.models import ErasureInstruction
from recovery_service.tests.test_journal import KEY, Writer

pytestmark = pytest.mark.django_db(transaction=True)


def withdrawal_fixture(now: datetime) -> tuple[Testimony, WithdrawalRequest]:
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="erasure-recovery@example.org")
    testimony = Testimony.objects.create(
        account=account,
        state="published",
        public_id="32",
        published_at=now,
        received_at=now,
    )
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="private body",
        language="en",
        submitted_at=now,
    )
    testimony.archived_revision = revision
    testimony.save(update_fields=["archived_revision"])
    request = WithdrawalRequest.objects.create(
        testimony=testimony,
        scope="testimony",
        requested_at=now,
        verified_at=now,
        blocked=True,
    )
    from core.protection import set_protection

    set_protection(testimony.pk, "withdrawal", request.pk)
    return testimony, request


def test_prepare_and_confirmation_survive_uncertain_retry() -> None:
    class ConfirmationFailure(Writer):
        def put_object(self, **kwargs: object) -> dict[str, object]:
            if self.calls:
                raise OSError("confirmation unavailable")
            return super().put_object(**kwargs)

    now = datetime.now(timezone(timedelta(hours=1)))
    testimony, request = withdrawal_fixture(now)
    identity = pyrage.x25519.Identity.generate()
    writer = ConfirmationFailure()
    with pytest.raises(OSError, match="confirmation unavailable"):
        erase_published_with_journal(
            request.pk, now, writer, "bucket", str(identity.to_public()), KEY
        )
    testimony.refresh_from_db()
    request.refresh_from_db()
    instruction = ErasureInstruction.objects.get(request_id=request.pk)
    assert testimony.state == "withdrawn" and request.journal_confirmed_at is None
    assert instruction.effective_at == now
    retry = Writer()
    erase_published_with_journal(
        request.pk,
        now + timedelta(minutes=3),
        retry,
        "bucket",
        str(identity.to_public()),
        KEY,
    )
    request.refresh_from_db()
    assert request.journal_confirmed_at is not None
    assert not ErasureInstruction.objects.filter(request_id=request.pk).exists()
    decoded = []
    for call in [writer.calls[0], retry.calls[0]]:
        content = cast(bytes, pyrage.decrypt(cast(bytes, call["Body"]), [identity]))
        decoded.append(json.loads(content)["record"])
    assert decoded[0]["stage"] == "prepared" and decoded[1]["stage"] == "committed"
    assert decoded[0]["operation_id"] == decoded[1]["operation_id"]
    assert (
        decoded[0]["effective_at"]
        == decoded[1]["effective_at"]
        == now.astimezone(UTC).isoformat()
    )
    assert decoded[0]["revision_id"] == instruction.revision_id


def test_outer_transaction_cannot_fake_erasure_commit() -> None:
    identity = pyrage.x25519.Identity.generate()
    with transaction.atomic():
        with pytest.raises(RuntimeError, match="commit boundary"):
            erase_published_with_journal(
                1, datetime.now(UTC), Writer(), "bucket", str(identity.to_public()), KEY
            )


def test_failed_prepare_keeps_testimony_and_no_local_instruction() -> None:
    class Failure(Writer):
        def put_object(self, **kwargs: object) -> dict[str, object]:
            raise OSError("journal unavailable")

    now = datetime.now(UTC)
    testimony, request = withdrawal_fixture(now)
    identity = pyrage.x25519.Identity.generate()
    with pytest.raises(OSError, match="journal unavailable"):
        erase_published_with_journal(
            request.pk, now, Failure(), "bucket", str(identity.to_public()), KEY
        )
    testimony.refresh_from_db()
    assert testimony.state == "published"
    assert not ErasureInstruction.objects.filter(request_id=request.pk).exists()


def test_completed_withdrawal_replays_against_pre_action_snapshot() -> None:
    from dataclasses import replace
    from uuid import uuid4

    from django.test import Client

    from core.models import IdentificationRecord
    from privacy_service.models import EditionMembership, EditionRelease
    from recovery_service.journal import RecoveryRecord
    from recovery_service.models import RecoveryCase
    from recovery_service.restore import replay_completed_testimony_withdrawals

    now = datetime.now(UTC)
    testimony, request = withdrawal_fixture(now)
    assert (
        testimony.archived_revision_id is not None and testimony.account_id is not None
    )
    release = EditionRelease.objects.create(edition_id="2026.0", state="published")
    EditionMembership.objects.create(
        release=release,
        testimony=testimony,
        revision_id=testimony.archived_revision_id,
        consent_path="self",
    )
    record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        123,
        testimony.pk,
        revision_id=testimony.archived_revision_id,
        account_id=testimony.account_id,
        public_id=32,
        request_id=request.pk,
        effective_at=now.isoformat(),
    )
    evidence = [record, replace(record, stage="committed")]
    assert replay_completed_testimony_withdrawals(evidence) == {testimony.pk}
    assert replay_completed_testimony_withdrawals(evidence) == {testimony.pk}
    testimony.refresh_from_db()
    release.refresh_from_db()
    assert testimony.state == "withdrawn" and testimony.withdrawn_at == now
    assert not Revision.objects.filter(testimony=testimony).exists()
    assert release.state == "blocked"
    assert (
        IdentificationRecord.objects.filter(
            kind="delete", email="erasure-recovery@example.org", at=now
        ).count()
        == 1
    )
    assert (
        RecoveryCase.objects.get(operation_id=record.operation_id).resolved_at is None
    )
    assert Client().get("/data/testimonies/32.json").status_code == 410


def test_completed_withdrawal_erases_older_backup_revision() -> None:
    from dataclasses import replace
    from uuid import uuid4

    from core.models import ParentalRequest
    from recovery_service.journal import RecoveryRecord
    from recovery_service.restore import replay_completed_testimony_withdrawals

    now = datetime.now(UTC)
    testimony, request = withdrawal_fixture(now)
    old_revision_id = testimony.archived_revision_id
    assert old_revision_id is not None and testimony.account_id is not None
    pending = Revision.objects.create(
        testimony=testimony, sequence=2, body="pending", language="en", submitted_at=now
    )
    parental = ParentalRequest.objects.create(
        revision=pending,
        parent_email="parent@example.org",
        token_hash="a" * 64,
        sent_at=now,
        expires_at=now + timedelta(days=1),
    )
    record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        123,
        testimony.pk,
        revision_id=old_revision_id + 100000,
        account_id=testimony.account_id,
        public_id=32,
        request_id=request.pk,
        effective_at=now.isoformat(),
    )
    assert replay_completed_testimony_withdrawals(
        [record, replace(record, stage="committed")]
    ) == {testimony.pk}
    testimony.refresh_from_db()
    assert testimony.state == "withdrawn"
    assert not ParentalRequest.objects.filter(pk=parental.pk).exists()
    assert not Revision.objects.filter(testimony=testimony).exists()


def test_unconfirmed_erasure_and_active_hold_never_remove_snapshot_content() -> None:
    from dataclasses import replace
    from uuid import uuid4

    from core.models import ModerationRecord
    from recovery_service.journal import RecoveryRecord
    from recovery_service.restore import replay_completed_testimony_withdrawals

    now = datetime.now(UTC)
    testimony, request = withdrawal_fixture(now)
    assert (
        testimony.archived_revision_id is not None and testimony.account_id is not None
    )
    record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        124,
        testimony.pk,
        revision_id=testimony.archived_revision_id,
        account_id=testimony.account_id,
        public_id=32,
        request_id=request.pk,
        effective_at=now.isoformat(),
    )
    with pytest.raises(ValueError, match="ambiguous"):
        replay_completed_testimony_withdrawals([record])
    hold = ModerationRecord.objects.create(
        testimony=testimony, decision="hold", actor="moderator", decided_at=now
    )
    testimony.active_legal_hold = hold
    testimony.save(update_fields=["active_legal_hold"])
    with pytest.raises(ValueError, match="legal hold"):
        replay_completed_testimony_withdrawals(
            [record, replace(record, stage="committed")]
        )
    testimony.refresh_from_db()
    assert (
        testimony.state == "published"
        and Revision.objects.filter(testimony=testimony).exists()
    )


def test_withdrawal_missing_from_snapshot_becomes_tombstone() -> None:
    from dataclasses import replace
    from uuid import uuid4

    from privacy_service.models import EditionGate
    from recovery_service.journal import RecoveryRecord
    from recovery_service.restore import replay_completed_testimony_withdrawals

    EditionGate.objects.get_or_create(pk=1)
    now = datetime.now(UTC)
    record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        125,
        80001,
        revision_id=80002,
        account_id=80003,
        public_id=80004,
        request_id=80005,
        effective_at=now.isoformat(),
    )
    replay_completed_testimony_withdrawals([record, replace(record, stage="committed")])
    tombstone = Testimony.objects.get(pk=80001)
    assert tombstone.public_id == "80004" and tombstone.state == "withdrawn"
    assert tombstone.withdrawn_at == now and tombstone.account_id is None


def test_account_only_closure_journals_exact_account_and_no_testimony() -> None:
    from privacy_service.operations import request_account_closure, verify_withdrawal
    from recovery_service.erasures import close_account_with_journal

    now = datetime.now(UTC)
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="account-only-recovery@example.org")
    target, token = request_account_closure(account.pk, now)
    verify_withdrawal(target, token, now, lambda _: None)
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    close_account_with_journal(
        target.request_id, now, writer, "bucket", str(identity.to_public()), KEY
    )
    assert not Account.objects.filter(pk=account.pk).exists()
    assert not ErasureInstruction.objects.filter(request_id=target.request_id).exists()
    assert len(writer.calls) == 2
    raw = cast(bytes, pyrage.decrypt(cast(bytes, writer.calls[0]["Body"]), [identity]))
    record = json.loads(raw)["record"]
    assert record["scope"] == "account" and record["account_id"] == account.pk
    assert record["testimony_id"] is None and record["revision_id"] is None


def test_unpublished_account_closure_journals_candidate_without_public_id() -> None:
    from privacy_service.operations import request_account_closure, verify_withdrawal
    from recovery_service.erasures import close_account_with_journal

    now = datetime.now(UTC)
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(
        email="unpublished-recovery@example.org", has_contributed=True
    )
    now = account.created_at + timedelta(seconds=1)
    testimony = Testimony.objects.create(account=account, received_at=now)
    revision = Revision.objects.create(
        testimony=testimony, sequence=1, submitted_at=now, body="private"
    )
    target, token = request_account_closure(account.pk, now)
    verify_withdrawal(target, token, now, lambda _: None)
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    close_account_with_journal(
        target.request_id, now, writer, "bucket", str(identity.to_public()), KEY
    )
    assert not Account.objects.filter(pk=account.pk).exists()
    assert not Testimony.objects.filter(pk=testimony.pk).exists()
    raw = cast(bytes, pyrage.decrypt(cast(bytes, writer.calls[0]["Body"]), [identity]))
    record = json.loads(raw)["record"]
    assert (
        record["testimony_id"] == testimony.pk and record["revision_id"] == revision.pk
    )
    assert record["public_id"] is None


def test_account_closure_replays_pre_action_published_snapshot() -> None:
    from dataclasses import replace
    from uuid import uuid4

    from core.models import IdentificationRecord
    from privacy_service.models import EditionMembership, EditionRelease
    from recovery_service.journal import RecoveryRecord
    from recovery_service.restore import replay_completed_account_closures

    initial = datetime.now(UTC)
    testimony, request = withdrawal_fixture(initial)
    assert (
        testimony.archived_revision_id is not None and testimony.account_id is not None
    )
    account = Account.objects.get(pk=testimony.account_id)
    account.has_contributed = True
    account.save(update_fields=["has_contributed"])
    at = account.created_at + timedelta(seconds=1)
    release = EditionRelease.objects.create(edition_id="2026.1", state="published")
    EditionMembership.objects.create(
        release=release,
        testimony=testimony,
        revision_id=testimony.archived_revision_id,
        consent_path="self",
    )
    record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        200,
        testimony.pk,
        revision_id=testimony.archived_revision_id,
        account_id=account.pk,
        public_id=32,
        request_id=request.pk,
        scope="account",
        effective_at=at.isoformat(),
    )
    evidence = [record, replace(record, stage="committed")]
    assert replay_completed_account_closures(evidence) == {account.pk}
    assert replay_completed_account_closures(evidence) == {account.pk}
    testimony.refresh_from_db()
    release.refresh_from_db()
    assert not Account.objects.filter(pk=account.pk).exists()
    assert testimony.state == "withdrawn" and testimony.withdrawn_at == at
    assert not Revision.objects.filter(testimony=testimony).exists()
    assert release.state == "blocked"
    assert (
        IdentificationRecord.objects.filter(
            kind="delete", email="erasure-recovery@example.org", at=at
        ).count()
        == 1
    )
    assert (
        IdentificationRecord.objects.filter(
            kind="account",
            email="erasure-recovery@example.org",
            at=at,
            account_created_at=account.created_at,
        ).count()
        == 1
    )


def test_account_closure_replays_unpublished_and_account_only_snapshots() -> None:
    from dataclasses import replace
    from uuid import uuid4

    from core.models import IdentificationRecord
    from recovery_service.journal import RecoveryRecord
    from recovery_service.restore import replay_completed_account_closures

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(
        email="draft-snapshot@example.org", has_contributed=True
    )
    at = account.created_at + timedelta(seconds=1)
    testimony = Testimony.objects.create(account=account, received_at=at)
    revision = Revision.objects.create(
        testimony=testimony, sequence=1, submitted_at=at, body="private"
    )
    record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        201,
        testimony.pk,
        revision_id=revision.pk,
        account_id=account.pk,
        scope="account",
        request_id=90001,
        effective_at=at.isoformat(),
    )
    replay_completed_account_closures([record, replace(record, stage="committed")])
    assert not Account.objects.filter(pk=account.pk).exists()
    assert not Testimony.objects.filter(pk=testimony.pk).exists()
    assert (
        IdentificationRecord.objects.filter(
            kind="account", email="draft-snapshot@example.org", at=at
        ).count()
        == 1
    )
    other = Account.objects.create(email="empty-snapshot@example.org")
    other_at = other.created_at + timedelta(seconds=1)
    other_record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        202,
        None,
        account_id=other.pk,
        scope="account",
        request_id=90002,
        effective_at=other_at.isoformat(),
    )
    replay_completed_account_closures(
        [other_record, replace(other_record, stage="committed")]
    )
    assert not Account.objects.filter(pk=other.pk).exists()
    assert not IdentificationRecord.objects.filter(
        email="empty-snapshot@example.org"
    ).exists()


def test_uncertain_account_closure_does_not_delete_snapshot() -> None:
    from uuid import uuid4

    from recovery_service.journal import RecoveryRecord
    from recovery_service.restore import replay_completed_account_closures

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="uncertain-snapshot@example.org")
    at = account.created_at + timedelta(seconds=1)
    record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        203,
        None,
        account_id=account.pk,
        scope="account",
        request_id=90003,
        effective_at=at.isoformat(),
    )
    with pytest.raises(ValueError, match="ambiguous"):
        replay_completed_account_closures([record])
    assert Account.objects.filter(pk=account.pk).exists()


def test_account_closure_replay_never_overrides_legal_hold_or_unknown_history() -> None:
    from dataclasses import replace
    from uuid import uuid4

    from core.models import ModerationRecord
    from recovery_service.journal import RecoveryRecord
    from recovery_service.restore import replay_completed_account_closures

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(
        email="held-account@example.org", has_contributed=True
    )
    at = account.created_at + timedelta(seconds=1)
    testimony = Testimony.objects.create(
        account=account, received_at=at, state="published", public_id="96"
    )
    revision = Revision.objects.create(
        testimony=testimony, sequence=1, submitted_at=at, body="private"
    )
    testimony.archived_revision = revision
    hold = ModerationRecord.objects.create(
        testimony=testimony, decision="hold", actor="moderator", decided_at=at
    )
    testimony.active_legal_hold = hold
    testimony.save(update_fields=["archived_revision", "active_legal_hold"])
    record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        210,
        testimony.pk,
        revision_id=revision.pk,
        account_id=account.pk,
        scope="account",
        public_id=96,
        request_id=91000,
        effective_at=at.isoformat(),
    )
    with pytest.raises(ValueError, match="legal hold"):
        replay_completed_account_closures([record, replace(record, stage="committed")])
    assert Account.objects.filter(pk=account.pk).exists()
    assert Revision.objects.filter(pk=revision.pk).exists()
    testimony.active_legal_hold = None
    testimony.save(update_fields=["active_legal_hold"])
    different = replace(record, testimony_id=testimony.pk + 100)
    with pytest.raises(ValueError, match="history is unresolved"):
        replay_completed_account_closures(
            [different, replace(different, stage="committed")]
        )
    assert Account.objects.filter(pk=account.pk).exists()
    assert Revision.objects.filter(pk=revision.pk).exists()


def test_account_closure_after_post_snapshot_submission_preserves_identification_clock() -> (
    None
):
    from dataclasses import replace
    from uuid import uuid4

    from core.models import IdentificationRecord
    from recovery_service.journal import RecoveryRecord
    from recovery_service.restore import replay_completed_account_closures

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="later-contribution@example.org")
    at = account.created_at + timedelta(seconds=1)
    record = RecoveryRecord(
        uuid4(),
        "erasure",
        "prepared",
        211,
        99001,
        revision_id=99002,
        account_id=account.pk,
        scope="account",
        request_id=99003,
        effective_at=at.isoformat(),
    )
    replay_completed_account_closures([record, replace(record, stage="committed")])
    assert not Account.objects.filter(pk=account.pk).exists()
    assert (
        IdentificationRecord.objects.filter(
            kind="account",
            email="later-contribution@example.org",
            account_created_at=account.created_at,
            at=at,
        ).count()
        == 1
    )
    assert (
        IdentificationRecord.objects.filter(
            kind="delete", email="later-contribution@example.org", at=at
        ).count()
        == 1
    )
