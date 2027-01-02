from datetime import timedelta
from hashlib import sha256

import pytest
from django.utils import timezone

from core.models import (
    Account,
    ConsentRecord,
    IdentificationRecord,
    ModerationRecord,
    ParentalRequest,
    Revision,
    Testimony,
)
from core.moderation import open_hold
from privacy_service.models import (
    EditionGate,
    EditionMembership,
    EditionRelease,
    WithdrawalConfirmation,
    WithdrawalRequest,
)
from privacy_service.operations import (
    ErasureUnavailable,
    InvalidConfirmation,
    ReleaseArtifact,
    RequestTarget,
    UnsafeRelease,
    activate_edition,
    erase_published_testimony,
    request_withdrawal,
    verify_withdrawal,
)


@pytest.mark.django_db(transaction=True)
def test_request_authority_and_exact_target_are_recorded_without_raw_token() -> None:
    now = timezone.now()
    account = Account.objects.create(email="owner@example.test", locale="en")
    testimony = Testimony.objects.create(account=account, received_at=now)
    with pytest.raises(InvalidConfirmation):
        request_withdrawal(account.pk + 1, testimony.pk, "testimony", now)
    assert not WithdrawalRequest.objects.exists()
    target, token = request_withdrawal(account.pk, testimony.pk, "testimony", now)
    proof = WithdrawalConfirmation.objects.get(request_id=target.request_id)
    assert proof.testimony_id == testimony.pk
    assert proof.scope == "testimony"
    assert proof.token_hash == sha256(token.encode()).hexdigest()
    assert proof.token_hash != token
    assert proof.expires_at == now + timedelta(minutes=15)
    assert not WithdrawalRequest.objects.get(pk=target.request_id).blocked


@pytest.mark.django_db(transaction=True)
def test_verified_withdrawal_blocks_edition_and_exact_proof_cannot_be_reused() -> None:
    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="owner@example.test", locale="en")
    testimony = Testimony.objects.create(
        account=account,
        state="published",
        public_id="1",
        received_at=now,
        published_at=now,
    )
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="text",
        language="en",
        submitted_at=now,
    )
    testimony.archived_revision = revision
    testimony.save(update_fields=["archived_revision"])
    release = EditionRelease.objects.create(
        edition_id="2026.0",
        state="published",
        digest="a" * 64,
        package_path="edition",
    )
    EditionMembership.objects.create(
        release=release, testimony=testimony, revision=revision, consent_path="self"
    )
    request = WithdrawalRequest.objects.create(
        testimony=testimony, scope="testimony", requested_at=now
    )
    WithdrawalConfirmation.objects.create(
        request=request,
        testimony=testimony,
        scope="testimony",
        token_hash=sha256(b"secret").hexdigest(),
        expires_at=now + timedelta(minutes=15),
    )
    target = RequestTarget(request.pk, testimony.pk, "testimony")
    calls: list[RequestTarget] = []
    with pytest.raises(InvalidConfirmation):
        verify_withdrawal(
            RequestTarget(request.pk, testimony.pk, "account"),
            "secret",
            now,
            calls.append,
        )
    verify_withdrawal(target, "secret", now, calls.append)
    release.refresh_from_db()
    request.refresh_from_db()
    assert release.state == "blocked"
    assert request.blocked and request.verified_at == now
    from core.protection import is_protected

    assert is_protected(testimony.pk)
    assert calls == [target]
    with pytest.raises(InvalidConfirmation):
        verify_withdrawal(target, "secret", now, calls.append)
    release.state = "candidate"
    release.save(update_fields=["state"])
    with pytest.raises(UnsafeRelease):
        activate_edition(release.pk, lambda artifact: None, lambda artifact: None)


@pytest.mark.django_db(transaction=True)
def test_journal_failure_rolls_back_restriction_and_preserves_proof() -> None:
    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="rollback@example.test", locale="en")
    testimony = Testimony.objects.create(account=account, received_at=now)
    request = WithdrawalRequest.objects.create(
        testimony=testimony, scope="testimony", requested_at=now
    )
    proof = WithdrawalConfirmation.objects.create(
        request=request,
        testimony=testimony,
        scope="testimony",
        token_hash=sha256(b"secret").hexdigest(),
        expires_at=now + timedelta(minutes=15),
    )

    def fail_journal(target: RequestTarget) -> None:
        raise OSError("journal unavailable")

    with pytest.raises(OSError):
        verify_withdrawal(
            RequestTarget(request.pk, testimony.pk, "testimony"),
            "secret",
            now,
            fail_journal,
        )
    proof.refresh_from_db()
    request.refresh_from_db()
    assert proof.consumed_at is None
    assert request.verified_at is None and not request.blocked
    from core.protection import is_protected

    assert not is_protected(testimony.pk)


@pytest.mark.django_db(transaction=True)
def test_proof_cannot_authorize_scope_changed_after_issuance() -> None:
    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="change@example.test", locale="en")
    testimony = Testimony.objects.create(account=account, received_at=now)
    request = WithdrawalRequest.objects.create(
        testimony=testimony, scope="testimony", requested_at=now
    )
    WithdrawalConfirmation.objects.create(
        request=request,
        testimony=testimony,
        scope="testimony",
        token_hash=sha256(b"secret").hexdigest(),
        expires_at=now + timedelta(minutes=15),
    )
    request.scope = "account"
    request.save(update_fields=["scope"])
    with pytest.raises(InvalidConfirmation):
        verify_withdrawal(
            RequestTarget(request.pk, testimony.pk, "account"),
            "secret",
            now,
            lambda target: None,
        )
    request.refresh_from_db()
    assert request.verified_at is None and not request.blocked


@pytest.mark.django_db(transaction=True)
def test_activation_racing_verification_cannot_leave_edition_public() -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import close_old_connections

    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="race@example.test", locale="en")
    testimony = Testimony.objects.create(
        account=account,
        state="published",
        public_id="2",
        received_at=now,
        published_at=now,
    )
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="text",
        language="en",
        submitted_at=now,
    )
    testimony.archived_revision = revision
    testimony.save(update_fields=["archived_revision"])
    release = EditionRelease.objects.create(
        edition_id="2026.1", state="candidate", digest="a" * 128, package_path="edition"
    )
    EditionMembership.objects.create(
        release=release, testimony=testimony, revision=revision, consent_path="self"
    )
    request = WithdrawalRequest.objects.create(
        testimony=testimony, scope="testimony", requested_at=now
    )
    WithdrawalConfirmation.objects.create(
        request=request,
        testimony=testimony,
        scope="testimony",
        token_hash=sha256(b"secret").hexdigest(),
        expires_at=now + timedelta(minutes=15),
    )
    target = RequestTarget(request.pk, testimony.pk, "testimony")
    barrier = Barrier(2)

    def activate() -> None:
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            try:
                activate_edition(
                    release.pk, lambda artifact: None, lambda artifact: None
                )
            except UnsafeRelease:
                pass
        finally:
            close_old_connections()

    def verify() -> None:
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            verify_withdrawal(target, "secret", now, lambda target: None)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        activation = pool.submit(activate)
        verification = pool.submit(verify)
        activation.result(timeout=15)
        verification.result(timeout=15)
    release.refresh_from_db()
    request.refresh_from_db()
    assert release.state in {"blocked", "candidate"}
    assert request.blocked


@pytest.mark.django_db(transaction=True)
def test_release_receipt_failure_leaves_verified_artifact_private() -> None:
    EditionGate.objects.get_or_create(pk=1)
    release = EditionRelease.objects.create(
        edition_id="2026.2", state="candidate", digest="a" * 128, package_path="edition"
    )
    seen: list[str] = []

    def verify(artifact: ReleaseArtifact) -> None:
        seen.append(artifact.digest)

    def fail_receipt(artifact: ReleaseArtifact) -> None:
        raise OSError("independent receipt unavailable")

    with pytest.raises(OSError):
        activate_edition(release.pk, verify, fail_receipt)
    release.refresh_from_db()
    assert release.state == "candidate"
    assert seen == ["a" * 128]


@pytest.mark.django_db(transaction=True)
def test_release_without_complete_artifact_fails_before_verification() -> None:
    EditionGate.objects.get_or_create(pk=1)
    release = EditionRelease.objects.create(edition_id="2026.3", state="candidate")
    calls: list[ReleaseArtifact] = []
    with pytest.raises(UnsafeRelease):
        activate_edition(release.pk, calls.append, calls.append)
    release.refresh_from_db()
    assert release.state == "candidate"
    assert not calls


@pytest.mark.django_db(transaction=True)
def test_erasure_journal_failure_after_commit_can_resume_without_erasing_again() -> (
    None
):
    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="erasure@example.test", locale="en")
    testimony = Testimony.objects.create(
        account=account,
        state="published",
        public_id="12",
        received_at=now,
        published_at=now,
    )
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="private body",
        language="en",
        display_name="private identity",
        submitted_at=now,
    )
    testimony.archived_revision = revision
    testimony.save(update_fields=["archived_revision"])
    consent = ConsentRecord.objects.create(
        testimony=testimony,
        revision=revision,
        declared_age_band="under-16",
        publication_consent_at=now,
        parental_consent_at=now,
        parental_method="email-link",
        parent_withdrawal_token_hash="a" * 64,
        consent_locale="en",
    )
    decision = ModerationRecord.objects.create(
        testimony=testimony,
        revision=revision,
        decision="approve",
        actor="moderator",
        decided_at=now,
    )
    release = EditionRelease.objects.create(
        edition_id="2026.4",
        state="blocked",
        frozen_snapshot={
            "testimonies": [
                {"public_id": "12", "body": "private body"},
                {"public_id": "13"},
            ]
        },
    )
    member = EditionMembership.objects.create(
        release=release, testimony=testimony, revision=revision, consent_path="parental"
    )
    request = WithdrawalRequest.objects.create(
        testimony=testimony,
        scope="testimony",
        requested_at=now,
        verified_at=now,
        blocked=True,
    )
    from core.protection import set_protection

    set_protection(testimony.pk, "withdrawal", request.pk)
    prepared: list[RequestTarget] = []

    def fail_confirmation(target: RequestTarget) -> None:
        raise OSError("journal unavailable")

    with pytest.raises(OSError):
        erase_published_testimony(request.pk, now, prepared.append, fail_confirmation)
    request.refresh_from_db()
    testimony.refresh_from_db()
    consent.refresh_from_db()
    decision.refresh_from_db()
    member.refresh_from_db()
    release.refresh_from_db()
    assert testimony.state == "withdrawn" and testimony.public_id == "12"
    assert testimony.account_id is None and testimony.received_at is None
    assert not Revision.objects.filter(testimony=testimony).exists()
    assert consent.revision_id is None and consent.declared_age_band is None
    assert (
        consent.parent_withdrawal_token_hash is None and consent.consent_locale is None
    )
    assert decision.revision_id is None and member.revision_id is None
    assert release.frozen_snapshot == {"testimonies": [{"public_id": "13"}]}
    assert request.erasure_committed_at == now and request.journal_confirmed_at is None
    assert (
        IdentificationRecord.objects.filter(
            kind="delete", email="erasure@example.test", at=now
        ).count()
        == 1
    )
    assert request.completed_at is None and request.blocked
    confirmed: list[RequestTarget] = []
    erase_published_testimony(request.pk, now, prepared.append, confirmed.append)
    request.refresh_from_db()
    assert len(prepared) == 1 and confirmed == prepared
    assert request.journal_confirmed_at == now and request.completed_at is None
    assert IdentificationRecord.objects.filter(kind="delete").count() == 1


@pytest.mark.django_db(transaction=True)
def test_legal_hold_defers_erasure_without_preparing_journal() -> None:
    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="hold@example.test", locale="en")
    testimony = Testimony.objects.create(
        account=account,
        state="published",
        public_id="14",
        received_at=now,
        published_at=now,
    )
    open_hold(testimony.pk, "moderator", "Legal hold", None, lambda _: None)
    request = WithdrawalRequest.objects.create(
        testimony=testimony,
        scope="testimony",
        requested_at=now,
        verified_at=now,
        blocked=True,
    )
    from core.protection import set_protection

    set_protection(testimony.pk, "withdrawal", request.pk)
    journal: list[RequestTarget] = []
    with pytest.raises(ErasureUnavailable):
        erase_published_testimony(request.pk, now, journal.append, journal.append)
    testimony.refresh_from_db()
    assert testimony.state == "published" and not journal


@pytest.mark.django_db(transaction=True)
def test_erasure_prepare_failure_preserves_private_content_and_prior_block() -> None:
    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="prepare@example.test", locale="en")
    testimony = Testimony.objects.create(
        account=account,
        state="published",
        public_id="15",
        received_at=now,
        published_at=now,
    )
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="retained until safe",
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

    def fail_prepare(target: RequestTarget) -> None:
        raise OSError("journal unavailable")

    with pytest.raises(OSError):
        erase_published_testimony(request.pk, now, fail_prepare, lambda target: None)
    request.refresh_from_db()
    revision.refresh_from_db()
    testimony.refresh_from_db()
    assert request.blocked and request.erasure_committed_at is None
    assert (
        testimony.state == "published" and testimony.archived_revision_id == revision.pk
    )
    assert revision.body == "retained until safe"


@pytest.mark.django_db(transaction=True)
def test_published_erasure_rolls_back_confirmation_and_snapshot_on_lifecycle_failure() -> (
    None
):
    from unittest.mock import patch

    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="rollback@example.test")
    testimony = Testimony.objects.create(
        account=account,
        state="published",
        public_id="15",
        received_at=now,
        published_at=now,
    )
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="retained",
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
    confirmation = WithdrawalConfirmation.objects.create(
        request=request,
        testimony=testimony,
        scope="testimony",
        token_hash="a" * 64,
        expires_at=now,
    )
    release = EditionRelease.objects.create(
        edition_id="2026.8",
        state="blocked",
        frozen_snapshot={"testimonies": [{"public_id": "15"}]},
    )
    EditionMembership.objects.create(
        release=release, testimony=testimony, revision=revision, consent_path="self"
    )

    def fail(_testimony: Testimony, _now: object) -> None:
        assert not WithdrawalConfirmation.objects.filter(pk=confirmation.pk).exists()
        raise RuntimeError("lifecycle mutation failed")

    with patch("privacy_service.operations.erase_published_payload", side_effect=fail):
        with pytest.raises(RuntimeError, match="lifecycle mutation failed"):
            erase_published_testimony(request.pk, now, lambda _: None, lambda _: None)

    testimony.refresh_from_db()
    release.refresh_from_db()
    request.refresh_from_db()
    assert WithdrawalConfirmation.objects.filter(pk=confirmation.pk).exists()
    assert release.frozen_snapshot == {"testimonies": [{"public_id": "15"}]}
    assert (
        testimony.state == "published" and testimony.archived_revision_id == revision.pk
    )
    assert Revision.objects.get(pk=revision.pk).body == "retained"
    assert request.erasure_committed_at is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("fail_before_consent", [False, True])
def test_published_erasure_deletes_parent_request_before_consent(
    fail_before_consent: bool,
) -> None:
    from typing import Any

    from django.db import connection

    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="order@example.test")
    testimony = Testimony.objects.create(
        account=account,
        state="published",
        public_id="19",
        received_at=now,
        published_at=now,
    )
    baseline = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="baseline",
        language="en",
        submitted_at=now,
    )
    pending = Revision.objects.create(
        testimony=testimony, sequence=2, body="pending", language="en", submitted_at=now
    )
    testimony.archived_revision = baseline
    testimony.save(update_fields=["archived_revision"])
    consent = ConsentRecord.objects.create(
        testimony=testimony,
        revision=baseline,
        declared_age_band="16-or-over",
        publication_consent_at=now,
    )
    parental = ParentalRequest.objects.create(
        revision=pending,
        parent_email="parent@example.test",
        token_hash="b" * 64,
        sent_at=now,
        expires_at=now + timedelta(days=1),
    )
    request = WithdrawalRequest.objects.create(
        testimony=testimony,
        scope="testimony",
        requested_at=now,
        verified_at=now,
        blocked=True,
    )
    seen: list[bool] = []

    def observe(execute: Any, sql: str, params: Any, many: bool, context: Any) -> Any:
        if sql.lower().startswith('update "core_consentrecord"'):
            assert not ParentalRequest.objects.filter(pk=parental.pk).exists()
            assert Testimony.objects.get(pk=testimony.pk).archived_revision_id is None
            seen.append(True)
            if fail_before_consent:
                raise RuntimeError("consent reduction failed")
        return execute(sql, params, many, context)

    with connection.execute_wrapper(observe):
        if fail_before_consent:
            with pytest.raises(RuntimeError, match="consent reduction failed"):
                erase_published_testimony(
                    request.pk, now, lambda _: None, lambda _: None
                )
        else:
            erase_published_testimony(request.pk, now, lambda _: None, lambda _: None)

    assert seen
    testimony.refresh_from_db()
    consent.refresh_from_db()
    if fail_before_consent:
        assert (
            testimony.archived_revision_id == baseline.pk
            and testimony.state == "published"
        )
        assert ParentalRequest.objects.filter(pk=parental.pk).exists()
        assert (
            consent.revision_id == baseline.pk
            and consent.declared_age_band == "16-or-over"
        )
        assert Revision.objects.filter(pk=pending.pk).exists()
    else:
        assert testimony.state == "withdrawn" and testimony.archived_revision_id is None
        assert not ParentalRequest.objects.filter(pk=parental.pk).exists()
        assert consent.revision_id is None and consent.declared_age_band is None
        assert not Revision.objects.filter(testimony=testimony).exists()
