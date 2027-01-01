from unittest.mock import patch

import pytest
from django.core import mail
from django.test import override_settings
from django.utils import timezone

from accounts.notification_recipient import load_account_email
from archive_service.tests.test_capture import published
from core.models import Account, ModerationRecord
from core.notification_content import load_moderation_content
from guestbook.notification_delivery import complete, dispatch_message
from notifications.models import OutcomeMessage
from notifications.service import deliver_one
from reports.notification_content import load_notice_delivery
from reports.operations import confirm_report, submit_report

pytestmark = pytest.mark.django_db(transaction=True)


def deliver(message: OutcomeMessage) -> str:
    return deliver_one(
        timezone.now(),
        complete=complete,
        load_moderation_content=load_moderation_content,
        load_account_email=load_account_email,
        load_notice_delivery=load_notice_delivery,
        message_id=message.pk,
    )


@pytest.mark.parametrize(
    ("condition", "reason", "statement_status"),
    [
        ("erased", "recipient-erased", "unavailable"),
        ("no-contact", "no-contact", "withheld"),
    ],
)
def test_account_withholding_updates_moderation_evidence(
    condition: str, reason: str, statement_status: str
) -> None:
    account = Account.objects.create(email="recipient@example.org", locale="en")
    record = ModerationRecord.objects.create(
        decision="return",
        actor="moderator",
        reason="Please clarify.",
        decided_at=timezone.now(),
    )
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        account=account,
        moderation_record=record,
        template="moderation_statement",
        locale="en",
        public_at_decision=False,
        created_at=timezone.now(),
    )
    if condition == "erased":
        account.delete()
    else:
        account.email = ""
        account.save(update_fields=["email"])
    assert deliver(message) == "withheld"
    message.refresh_from_db()
    record.refresh_from_db()
    assert message.withheld_reason == reason
    assert record.statement_status == statement_status
    assert record.statement_sent_at is None
    assert not mail.outbox


def test_lookup_can_observe_account_erasure_after_claim() -> None:
    account = Account.objects.create(email="recipient@example.org", locale="en")
    record = ModerationRecord.objects.create(
        decision="return", actor="moderator", decided_at=timezone.now()
    )
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        account=account,
        moderation_record=record,
        template="moderation_statement",
        locale="en",
        public_at_decision=False,
        created_at=timezone.now(),
    )

    def erase_during_lookup(account_id: int) -> None:
        Account.objects.filter(pk=account_id).delete()
        return None

    assert (
        deliver_one(
            timezone.now(),
            complete=complete,
            load_moderation_content=load_moderation_content,
            load_account_email=erase_during_lookup,
            load_notice_delivery=load_notice_delivery,
            message_id=message.pk,
        )
        == "withheld"
    )
    message.refresh_from_db()
    record.refresh_from_db()
    assert message.withheld_reason == "recipient-erased"
    assert record.statement_status == "unavailable"
    assert not mail.outbox


@pytest.mark.parametrize("condition", ["erased", "no-contact"])
def test_report_acknowledgement_is_withheld_without_reporter_contact(
    condition: str,
) -> None:
    published()
    now = timezone.now()
    token = submit_report(
        "1",
        "spam",
        "private grounds",
        "en",
        "reporter@example.org",
        "192.0.2.10",
        now,
        dispatch=dispatch_message,
    )
    assert token is not None
    with patch("notifications.service.transaction.on_commit"):
        notice = confirm_report(token, now, dispatch=dispatch_message)
    message = OutcomeMessage.objects.get(notice=notice, template="report_received")
    if condition == "erased":
        notice.delete()
    else:
        notice.notifier_contact = None
        notice.save(update_fields=["notifier_contact"])
    assert deliver(message) == "withheld"
    message.refresh_from_db()
    assert message.withheld_reason == (
        "recipient-erased" if condition == "erased" else "no-contact"
    )
    assert not mail.outbox


def test_missing_urgent_notice_is_failure_not_reporter_withholding() -> None:
    published()
    with patch("notifications.service.transaction.on_commit"):
        submit_report(
            "1",
            "csam",
            "private grounds",
            "en",
            None,
            "192.0.2.11",
            timezone.now(),
            dispatch=dispatch_message,
        )
    message = OutcomeMessage.objects.get(template="report_urgent_alert")
    assert message.notice is not None
    message.notice.delete()
    assert deliver(message) == "failed"
    message.refresh_from_db()
    assert message.withheld_reason is None
    assert message.failure is None
    assert message.failure_reason == "missing-notice"
    assert message.attempts == 1
    assert not mail.outbox


@override_settings(REPORT_URGENT_ALERT_EMAIL="")
def test_missing_custodian_address_is_failure_not_withholding() -> None:
    published()
    with patch("notifications.service.transaction.on_commit"):
        submit_report(
            "1",
            "csam",
            "private grounds",
            "en",
            None,
            "192.0.2.12",
            timezone.now(),
            dispatch=dispatch_message,
        )
    message = OutcomeMessage.objects.get(template="report_urgent_alert")
    assert deliver(message) == "failed"
    message.refresh_from_db()
    assert message.withheld_reason is None
    assert message.failure == "transient"
    assert message.failure_reason == "invalid-custodian"
    assert message.attempts == 1
    assert not mail.outbox
