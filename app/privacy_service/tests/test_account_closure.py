from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event
from time import monotonic, sleep

import pytest
from django.db import close_old_connections, connection
from django.utils import timezone

from accounts.authentication import issue_sign_in, redeem_sign_in
from accounts.models import SignInToken
from core.models import (
    Account,
    ConsentRecord,
    IdentificationRecord,
    ParentalRequest,
    Revision,
    Testimony,
)
from core.moderation import open_hold
from privacy_service.models import EditionGate, WithdrawalRequest
from privacy_service.operations import (
    ErasureUnavailable,
    RequestTarget,
    close_account,
    request_account_closure,
    verify_withdrawal,
)

pytestmark = pytest.mark.django_db(transaction=True)


def test_closure_without_contribution_removes_account_and_old_signin_link() -> None:
    EditionGate.objects.get_or_create(pk=1)
    now = timezone.now()
    account = Account.objects.create(email="account@example.org")
    old_token = issue_sign_in(account.email, now)
    target, token = request_account_closure(account.pk, now)
    verify_withdrawal(target, token, now + timedelta(seconds=1), lambda _: None)
    prepared: list[RequestTarget] = []
    confirmed: list[RequestTarget] = []
    close_account(
        target.request_id, now + timedelta(seconds=2), prepared.append, confirmed.append
    )
    assert prepared == [target]
    assert confirmed == [target]
    assert not Account.objects.filter(pk=account.pk).exists()
    assert not SignInToken.objects.exists()
    assert redeem_sign_in(old_token, "en", now + timedelta(seconds=3)) is None
    assert not IdentificationRecord.objects.exists()
    request = WithdrawalRequest.objects.get(pk=target.request_id)
    assert request.account is None and request.journal_confirmed_at is not None
    assert request.completed_at is None


def test_closure_deletes_never_published_submission_without_tombstone() -> None:
    EditionGate.objects.get_or_create(pk=1)
    now = timezone.now()
    account = Account.objects.create(email="writer@example.org", has_contributed=True)
    testimony = Testimony.objects.create(account=account, received_at=now)
    revision = Revision.objects.create(
        testimony=testimony, sequence=1, submitted_at=now, body="private", language="en"
    )
    ConsentRecord.objects.create(
        testimony=testimony,
        revision=revision,
        declared_age_band="16-or-over",
        publication_consent_at=now,
        consent_locale="en",
    )
    target, token = request_account_closure(account.pk, now)
    verify_withdrawal(target, token, now + timedelta(seconds=1), lambda _: None)
    close_account(
        target.request_id, now + timedelta(seconds=2), lambda _: None, lambda _: None
    )
    assert not Testimony.objects.filter(pk=testimony.pk).exists()
    assert not Revision.objects.exists()
    assert not ConsentRecord.objects.exists()
    assert set(IdentificationRecord.objects.values_list("kind", flat=True)) == {
        "account",
        "delete",
    }


def test_redemption_waiting_for_closure_cannot_reactivate_old_account() -> None:
    EditionGate.objects.get_or_create(pk=1)
    now = timezone.now()
    account = Account.objects.create(email="race@example.org")
    old_token = issue_sign_in(account.email, now)
    target, token = request_account_closure(account.pk, now)
    verify_withdrawal(target, token, now + timedelta(seconds=1), lambda _: None)
    locked, release, redeem_started = Event(), Event(), Event()
    redeem_backend: list[int] = []

    def prepare(_: RequestTarget) -> None:
        locked.set()
        assert release.wait(timeout=5)

    def perform_closure() -> None:
        close_old_connections()
        try:
            close_account(
                target.request_id, now + timedelta(seconds=2), prepare, lambda _: None
            )
        finally:
            close_old_connections()

    def redeem() -> Account | None:
        close_old_connections()
        try:
            with connection.cursor() as cursor:
                cursor.execute("select pg_backend_pid()")
                row = cursor.fetchone()
                assert row is not None
                redeem_backend.append(row[0])
            redeem_started.set()
            return redeem_sign_in(old_token, "en", now + timedelta(seconds=3))
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        closure = pool.submit(perform_closure)
        try:
            assert locked.wait(timeout=5)
            redemption = pool.submit(redeem)
            assert redeem_started.wait(timeout=5)
            deadline = monotonic() + 5
            while True:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "select wait_event_type from pg_stat_activity where pid = %s",
                        [redeem_backend[0]],
                    )
                    row = cursor.fetchone()
                if row is not None and row[0] == "Lock":
                    break
                if monotonic() >= deadline:
                    pytest.fail("redemption did not wait for closure's email lock")
                sleep(0.01)
        finally:
            release.set()
        closure.result(timeout=5)
        assert redemption.result(timeout=5) is None
    assert not Account.objects.filter(pk=account.pk).exists()
    assert WithdrawalRequest.objects.get(pk=target.request_id).testimony is None


def test_hold_prevents_account_closure_and_journal_prepare() -> None:
    EditionGate.objects.get_or_create(pk=1)
    now = timezone.now()
    account = Account.objects.create(email="held@example.org", has_contributed=True)
    testimony = Testimony.objects.create(account=account, received_at=now)
    open_hold(testimony.pk, "moderator", "Legal hold", None, lambda _: None)
    target, token = request_account_closure(account.pk, now)
    verify_withdrawal(target, token, now + timedelta(seconds=1), lambda _: None)
    prepared: list[RequestTarget] = []
    with pytest.raises(ErasureUnavailable):
        close_account(
            target.request_id,
            now + timedelta(seconds=2),
            prepared.append,
            lambda _: None,
        )
    assert not prepared
    assert Account.objects.filter(pk=account.pk).exists()
    assert Testimony.objects.filter(pk=testimony.pk).exists()


def test_failed_confirmation_can_resume_after_closure_without_repeating_erasure() -> (
    None
):
    EditionGate.objects.get_or_create(pk=1)
    now = timezone.now()
    account = Account.objects.create(email="retry@example.org", has_contributed=True)
    target, token = request_account_closure(account.pk, now)
    verify_withdrawal(target, token, now + timedelta(seconds=1), lambda _: None)
    prepared: list[RequestTarget] = []

    def fail(_: RequestTarget) -> None:
        raise OSError("independent journal unavailable")

    with pytest.raises(OSError):
        close_account(
            target.request_id, now + timedelta(seconds=2), prepared.append, fail
        )
    assert not Account.objects.filter(pk=account.pk).exists()
    assert IdentificationRecord.objects.filter(kind="account").count() == 1
    confirmed: list[RequestTarget] = []
    close_account(
        target.request_id, now + timedelta(seconds=3), prepared.append, confirmed.append
    )
    assert prepared == [target]
    assert confirmed == [target]
    assert IdentificationRecord.objects.filter(kind="account").count() == 1


def test_published_closure_leaves_tombstone_and_reduces_consent() -> None:
    EditionGate.objects.get_or_create(pk=1)
    now = timezone.now()
    account = Account.objects.create(
        email="published@example.org", has_contributed=True
    )
    testimony = Testimony.objects.create(
        account=account,
        received_at=now,
        published_at=now,
        state="published",
        public_id="321",
        licence="CC-BY-4.0",
    )
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="private text",
        language="en",
        submitted_at=now,
        reviewed_at=now,
        revision_number=1,
        live_at=now,
        identity_mode="anonymous",
    )
    testimony.archived_revision = revision
    testimony.save(update_fields=["archived_revision"])
    consent = ConsentRecord.objects.create(
        testimony=testimony,
        revision=revision,
        declared_age_band="16-or-over",
        publication_consent_at=now,
        consent_locale="en",
    )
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
    target, token = request_account_closure(account.pk, now)
    verify_withdrawal(target, token, now + timedelta(seconds=1), lambda _: None)
    close_account(
        target.request_id, now + timedelta(seconds=2), lambda _: None, lambda _: None
    )
    testimony.refresh_from_db()
    consent.refresh_from_db()
    assert testimony.state == "withdrawn" and testimony.public_id == "321"
    assert testimony.archived_revision is None and testimony.account is None
    assert testimony.published_at is None and testimony.received_at is None
    assert consent.revision is None and consent.declared_age_band is None
    assert not ParentalRequest.objects.filter(pk=parental.pk).exists()
    assert not Revision.objects.filter(testimony=testimony).exists()
    assert not Account.objects.filter(pk=account.pk).exists()
    assert set(IdentificationRecord.objects.values_list("kind", flat=True)) == {
        "account",
        "delete",
    }
