from datetime import timedelta
from unittest.mock import patch

import pytest
from django.core import mail
from django.db import transaction
from django.utils import timezone

from accounts.notification_recipient import load_account_email
from accounts.retention import expire_due_parental_requests
from core.domain import OperationRefused
from core.models import Account, ParentalRequest, Revision, Testimony
from core.notification_content import load_moderation_content
from guestbook.notification_delivery import complete, dispatch_message
from guestbook.parental_expiry import expire_and_notify
from notifications.models import OutcomeMessage
from notifications.service import deliver_one, queue_outcome
from privacy_service.models import EditionGate
from reports.notification_content import load_notice_delivery

pytestmark = pytest.mark.django_db(transaction=True)


def due_request(state: str = "pending") -> tuple[Testimony, ParentalRequest]:
    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="child@example.com", locale="fr")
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
        state=state,
        body="private",
        language="fr",
        submitted_at=now,
    )
    request = ParentalRequest.objects.create(
        revision=revision,
        parent_email="parent@example.com",
        token_hash="a" * 64,
        sent_at=now - timedelta(days=31),
        expires_at=now - timedelta(days=1),
    )
    return testimony, request


def test_expiry_and_outcome_commit_together_without_parent_address() -> None:
    testimony, request = due_request()
    assert (
        expire_and_notify(
            testimony.pk, request.pk, timezone.now(), dispatch=dispatch_message
        )
        == "edit-request-expired"
    )
    assert not ParentalRequest.objects.filter(pk=request.pk).exists()
    message = OutcomeMessage.objects.get()
    assert message.account_id == testimony.account_id
    assert message.locale == "fr" and message.template == "parental_expired_edit"
    assert "parent@example.com" not in str(message.__dict__)
    message.refresh_from_db()
    assert message.state == "sent"
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["child@example.com"]
    assert "expiré" in str(mail.outbox[0].body)
    assert (
        deliver_one(
            timezone.now(),
            complete=complete,
            load_moderation_content=load_moderation_content,
            load_account_email=load_account_email,
            load_notice_delivery=load_notice_delivery,
        )
        == "empty"
    )


def test_due_selection_rechecks_stale_and_missing_targets() -> None:
    testimony, request = due_request()
    now = timezone.now()
    ParentalRequest.objects.filter(pk=request.pk).update(
        expires_at=now + timedelta(days=1)
    )
    assert (
        expire_due_parental_requests(now, expire=lambda *_: "unexpected").expired == 0
    )

    with patch(
        "core.operations.due_parental_requests",
        return_value=[(testimony.pk, request.pk), (testimony.pk + 100000, request.pk)],
    ):
        result = expire_due_parental_requests(
            now,
            expire=lambda t, r, at: expire_and_notify(
                t, r, at, dispatch=dispatch_message
            ),
        )
    assert result.expired == 0
    assert result.deferred == 2
    assert ParentalRequest.objects.filter(pk=request.pk).exists()


def test_outcome_enqueue_failure_rolls_back_expiry() -> None:
    testimony, request = due_request()
    with (
        patch(
            "guestbook.parental_expiry.queue_outcome",
            side_effect=RuntimeError("failure"),
        ),
        pytest.raises(RuntimeError),
    ):
        expire_and_notify(
            testimony.pk, request.pk, timezone.now(), dispatch=dispatch_message
        )
    assert ParentalRequest.objects.filter(pk=request.pk).exists()
    assert not OutcomeMessage.objects.exists()


def test_returned_expiry_produces_no_notification() -> None:
    testimony, request = due_request("returned")
    assert (
        expire_and_notify(
            testimony.pk, request.pk, timezone.now(), dispatch=dispatch_message
        )
        == "returned-request-expired"
    )
    assert not OutcomeMessage.objects.exists()


def test_failed_provider_handoff_is_ambiguous_and_never_automatically_retried() -> None:
    account = Account.objects.create(email="owner@example.com", locale="en")
    with patch("notifications.service.send_mail", side_effect=OSError("uncertain")):
        with transaction.atomic():
            message = queue_outcome(
                account.pk,
                account.locale,
                "parental_expired_edit",
                timezone.now(),
                dispatch=dispatch_message,
            )
    message.refresh_from_db()
    assert message.state == "ambiguous"
    assert message.failure is None
    assert message.failure_reason is None
    assert message.attempts == 1
    assert (
        deliver_one(
            timezone.now(),
            complete=complete,
            load_moderation_content=load_moderation_content,
            load_account_email=load_account_email,
            load_notice_delivery=load_notice_delivery,
        )
        == "empty"
    )


def test_missing_template_is_known_before_provider_handoff() -> None:
    from django.template import TemplateDoesNotExist

    account = Account.objects.create(email="owner@example.com", locale="en")
    with (
        patch(
            "notifications.service.render_to_string",
            side_effect=TemplateDoesNotExist("missing"),
        ),
        patch("notifications.service.send_mail") as send,
        transaction.atomic(),
    ):
        message = queue_outcome(
            account.pk,
            account.locale,
            "parental_expired_edit",
            timezone.now(),
            dispatch=dispatch_message,
        )
    message.refresh_from_db()
    assert message.state == "failed"
    assert message.failure == "transient"
    assert message.failure_reason == "missing-template"
    assert message.attempts == 1
    send.assert_not_called()


def test_delivery_follows_commit_and_rollback_sends_nothing() -> None:
    account = Account.objects.create(email="owner@example.com", locale="en")
    with patch("notifications.service.send_mail", return_value=1) as send:
        with transaction.atomic():
            message = queue_outcome(
                account.pk,
                account.locale,
                "parental_expired_edit",
                timezone.now(),
                dispatch=dispatch_message,
            )
            send.assert_not_called()
        send.assert_called_once()
        message.refresh_from_db()
        assert message.state == "sent"

        with pytest.raises(ValueError), transaction.atomic():
            queue_outcome(
                account.pk,
                account.locale,
                "parental_expired_edit",
                timezone.now(),
                dispatch=dispatch_message,
            )
            raise ValueError("rollback")
        send.assert_called_once()
    assert OutcomeMessage.objects.count() == 1


def test_new_message_does_not_send_an_older_pending_message() -> None:
    account = Account.objects.create(email="owner@example.com", locale="en")
    old = OutcomeMessage.objects.create(
        recipient_kind="account",
        account=account,
        template="parental_expired_edit",
        locale="en",
        created_at=timezone.now(),
    )
    with transaction.atomic():
        new = queue_outcome(
            account.pk,
            account.locale,
            "parental_expired_edit",
            timezone.now(),
            dispatch=dispatch_message,
        )
    old.refresh_from_db()
    new.refresh_from_db()
    assert old.state == "pending"
    assert new.state == "sent"
    assert len(mail.outbox) == 1


def test_delivery_uses_current_account_address_without_copying_it_to_queue() -> None:
    account = Account.objects.create(email="old@example.org", locale="en")
    with patch("notifications.service.transaction.on_commit"):
        with transaction.atomic():
            message = queue_outcome(
                account.pk,
                account.locale,
                "parental_expired_edit",
                timezone.now(),
                dispatch=dispatch_message,
            )
    assert "old@example.org" not in str(message.__dict__)
    account.email = "new@example.org"
    account.save(update_fields=["email"])
    assert (
        deliver_one(
            timezone.now(),
            complete=complete,
            load_moderation_content=load_moderation_content,
            load_account_email=load_account_email,
            load_notice_delivery=load_notice_delivery,
            message_id=message.pk,
        )
        == "sent"
    )
    assert mail.outbox[0].to == ["new@example.org"]


def test_manual_delivery_command_uses_the_same_completion_wiring() -> None:
    from io import StringIO

    from django.core.management import call_command

    account = Account.objects.create(email="owner@example.com", locale="en")
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        account=account,
        template="parental_expired_edit",
        locale="en",
        created_at=timezone.now(),
    )
    output = StringIO()
    call_command("deliver_outcomes", stdout=output)
    message.refresh_from_db()
    assert message.state == "sent"
    assert len(mail.outbox) == 1
    assert "outcome messages sent: 1" in output.getvalue()


def test_stale_expiry_is_refused_without_message() -> None:
    testimony, request = due_request()
    request.expires_at = timezone.now() + timedelta(days=1)
    request.save(update_fields=["expires_at"])
    with pytest.raises(OperationRefused):
        expire_and_notify(
            testimony.pk, request.pk, timezone.now(), dispatch=dispatch_message
        )
    assert ParentalRequest.objects.filter(pk=request.pk).exists()
    assert not OutcomeMessage.objects.exists()


def test_two_workers_do_not_send_the_same_claimed_message() -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from django.db import connections

    account = Account.objects.create(email="owner@example.com", locale="en")
    with patch("notifications.service.transaction.on_commit"):
        with transaction.atomic():
            message = queue_outcome(
                account.pk,
                account.locale,
                "parental_expired_edit",
                timezone.now(),
                dispatch=dispatch_message,
            )
    started = Event()
    release = Event()

    def send(*args: object, **kwargs: object) -> int:
        started.set()
        assert release.wait(timeout=5)
        return 1

    def worker() -> str:
        try:
            return deliver_one(
                timezone.now(),
                complete=complete,
                load_moderation_content=load_moderation_content,
                load_account_email=load_account_email,
                load_notice_delivery=load_notice_delivery,
            )
        finally:
            connections.close_all()

    with (
        patch("notifications.service.send_mail", side_effect=send) as delivery,
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        first = pool.submit(worker)
        assert started.wait(timeout=5)
        second = pool.submit(worker)
        assert second.result(timeout=5) == "empty"
        release.set()
        assert first.result(timeout=5) == "sent"
    message.refresh_from_db()
    assert message.state == "sent"
    assert delivery.call_count == 1


def test_open_appeal_blocks_expiry_and_queues_nothing() -> None:
    from core.models import OperatorCase

    testimony, request = due_request()
    OperatorCase.objects.create(
        kind="appeal",
        target_testimony=testimony,
        state="open",
        opened_at=timezone.now(),
    )
    with pytest.raises(OperationRefused):
        expire_and_notify(
            testimony.pk, request.pk, timezone.now(), dispatch=dispatch_message
        )
    assert ParentalRequest.objects.filter(pk=request.pk).exists()
    assert not OutcomeMessage.objects.exists()


def test_expiry_waits_for_concurrent_appeal_registration() -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from django.db import connections

    from core.models import OperatorCase

    testimony, request = due_request()
    locked = Event()
    release = Event()

    def register() -> None:
        try:
            with transaction.atomic():
                EditionGate.objects.select_for_update().get(pk=1)
                locked_testimony = Testimony.objects.select_for_update().get(
                    pk=testimony.pk
                )
                OperatorCase.objects.create(
                    kind="appeal",
                    target_testimony=locked_testimony,
                    state="open",
                    opened_at=timezone.now(),
                )
                locked.set()
                assert release.wait(timeout=5)
        finally:
            connections.close_all()

    def expire() -> str:
        try:
            expire_and_notify(
                testimony.pk, request.pk, timezone.now(), dispatch=dispatch_message
            )
            return "expired"
        except OperationRefused:
            return "deferred"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        registration = pool.submit(register)
        assert locked.wait(timeout=5)
        expiration = pool.submit(expire)
        release.set()
        registration.result(timeout=5)
        assert expiration.result(timeout=5) == "deferred"
    assert ParentalRequest.objects.filter(pk=request.pk).exists()
    assert not OutcomeMessage.objects.exists()
