from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.notification_recipient import load_account_email
from accounts.rate_limits import RateLimitExceeded
from archive_service.tests.test_capture import published
from core.notification_content import load_moderation_content
from guestbook.notification_delivery import complete, dispatch_message
from notifications.models import OutcomeMessage
from reports.models import Notice, PendingReport
from reports.notification_content import load_notice_delivery
from reports.operations import ReportRefused, confirm_report, submit_report

pytestmark = pytest.mark.django_db(transaction=True)


def test_email_report_requires_confirmation_and_preserves_visibility() -> None:
    testimony = published()
    now = timezone.now()
    token = submit_report(
        "1",
        "impersonation",
        "This uses my name",
        "en",
        "reporter@example.org",
        "192.0.2.1",
        now,
        dispatch=dispatch_message,
    )
    assert token is not None
    assert PendingReport.objects.count() == 1
    assert not Notice.objects.exists()
    testimony.refresh_from_db()
    assert testimony.state == "published" and testimony.contributor_hiding is None

    notice = confirm_report(
        token, now + timedelta(minutes=1), dispatch=dispatch_message
    )
    assert notice.priority == "high"
    assert notice.notifier_contact == "reporter@example.org"
    assert not PendingReport.objects.exists()
    assert OutcomeMessage.objects.filter(
        notice=notice, template="report_received"
    ).exists()
    with pytest.raises(ReportRefused):
        confirm_report(token, now + timedelta(minutes=2), dispatch=dispatch_message)


def test_anonymous_csam_report_is_accepted_without_hiding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    testimony = published()
    monkeypatch.setattr(
        "notifications.service.deliver_one", lambda *args, **kwargs: "pending"
    )
    token = submit_report(
        "1",
        "csam",
        "A report",
        "fr",
        None,
        "192.0.2.2",
        timezone.now(),
        dispatch=dispatch_message,
    )
    assert token is None
    notice = Notice.objects.get()
    assert notice.priority == "urgent" and notice.notifier_contact is None
    assert OutcomeMessage.objects.filter(
        notice=notice, template="report_urgent_alert"
    ).exists()
    testimony.refresh_from_db()
    assert testimony.state == "published" and testimony.active_legal_hold is None


def test_expired_confirmation_cannot_enter_review() -> None:
    published()
    now = timezone.now()
    token = submit_report(
        "1",
        "spam",
        "Advertising",
        "en",
        "reporter@example.org",
        "192.0.2.3",
        now,
        dispatch=dispatch_message,
    )
    assert token is not None
    with pytest.raises(ReportRefused):
        confirm_report(token, now + timedelta(hours=24), dispatch=dispatch_message)
    assert not Notice.objects.exists()


def test_notice_and_case_roll_back_when_enqueue_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from core.models import OperatorCase

    published()

    def fail_enqueue(_notice: object, _now: object, **_kwargs: object) -> None:
        raise RuntimeError("enqueue failed")

    monkeypatch.setattr("notifications.service.queue_notice_effects", fail_enqueue)
    with pytest.raises(RuntimeError, match="enqueue failed"):
        submit_report(
            "1",
            "csam",
            "A report",
            "fr",
            None,
            "192.0.2.2",
            timezone.now(),
            dispatch=dispatch_message,
        )
    assert not Notice.objects.exists()
    assert not OperatorCase.objects.filter(kind="report").exists()


def test_repeated_reports_share_case_but_email_limit_is_enforced() -> None:
    published()
    now = timezone.now()
    notices = []
    for number in range(3):
        token = submit_report(
            "1",
            "spam",
            f"Grounds {number}",
            "en",
            "reporter@example.org",
            "192.0.2.4",
            now,
            dispatch=dispatch_message,
        )
        assert token is not None
        notices.append(confirm_report(token, now, dispatch=dispatch_message))
    assert len({notice.case_id for notice in notices}) == 1
    token = submit_report(
        "1",
        "spam",
        "Additional grounds",
        "en",
        "reporter@example.org",
        "192.0.2.4",
        now,
        dispatch=dispatch_message,
    )
    assert token is not None
    with pytest.raises(RateLimitExceeded):
        confirm_report(token, now, dispatch=dispatch_message)
    assert Notice.objects.count() == 3
    assert PendingReport.objects.count() == 1


def test_urgent_report_alert_is_attempted_at_commit_and_contains_no_grounds() -> None:
    from django.core import mail

    published()
    submit_report(
        "1",
        "csam",
        "private grounds",
        "en",
        None,
        "192.0.2.5",
        timezone.now(),
        dispatch=dispatch_message,
    )
    effect = OutcomeMessage.objects.get(template="report_urgent_alert")
    assert effect.state == "sent"
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["alerts@example.org"]
    assert "private grounds" not in mail.outbox[0].body


def test_acknowledgement_uses_current_contact_and_only_public_facts() -> None:
    from unittest.mock import patch

    from django.core import mail

    from notifications.service import deliver_one

    published()
    now = timezone.now()
    token = submit_report(
        "1",
        "spam",
        "private grounds",
        "en",
        "old@example.org",
        "192.0.2.8",
        now,
        dispatch=dispatch_message,
    )
    assert token is not None
    with patch("notifications.service.transaction.on_commit"):
        notice = confirm_report(token, now, dispatch=dispatch_message)
    message = OutcomeMessage.objects.get(notice=notice, template="report_received")
    assert "old@example.org" not in str(message.__dict__)
    assert "private grounds" not in str(message.__dict__)
    notice.notifier_contact = "new@example.org"
    notice.save(update_fields=["notifier_contact"])
    assert (
        deliver_one(
            now,
            complete=complete,
            load_moderation_content=load_moderation_content,
            load_account_email=load_account_email,
            load_notice_delivery=load_notice_delivery,
            message_id=message.pk,
        )
        == "sent"
    )
    assert mail.outbox[0].to == ["new@example.org"]
    assert "testimony 1" in mail.outbox[0].body
    assert "private grounds" not in mail.outbox[0].body


def test_uncertain_alert_is_visible_and_not_automatically_retried(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from notifications.service import deliver_one

    published()

    def fail(*args: object, **kwargs: object) -> int:
        raise OSError("uncertain provider response")

    monkeypatch.setattr("notifications.service.send_mail", fail)
    submit_report(
        "1",
        "csam",
        "sensitive",
        "en",
        None,
        "192.0.2.6",
        timezone.now(),
        dispatch=dispatch_message,
    )
    effect = OutcomeMessage.objects.get(template="report_urgent_alert")
    assert effect.state == "ambiguous"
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


def test_later_urgent_grounds_escalate_existing_report_case() -> None:
    published()
    now = timezone.now()
    low = submit_report(
        "1",
        "spam",
        "advertising",
        "en",
        "reporter@example.org",
        "192.0.2.7",
        now,
        dispatch=dispatch_message,
    )
    assert low is not None
    first = confirm_report(low, now, dispatch=dispatch_message)
    urgent = submit_report(
        "1",
        "threat",
        "threat",
        "en",
        "reporter@example.org",
        "192.0.2.7",
        now,
        dispatch=dispatch_message,
    )
    assert urgent is not None
    second = confirm_report(urgent, now, dispatch=dispatch_message)
    assert first.case_id == second.case_id
    second.case.refresh_from_db()
    assert second.case.deadline_at == now + timedelta(days=1)
    assert OutcomeMessage.objects.filter(
        notice=second, template="report_urgent_alert"
    ).exists()


def test_ip_limit_is_enforced_without_storing_address() -> None:
    from accounts.models import RateLimitEvent

    published()
    now = timezone.now()
    for number in range(10):
        submit_report(
            "1",
            "spam",
            f"Report {number}",
            "en",
            f"person{number}@example.org",
            "192.0.2.8",
            now,
            dispatch=dispatch_message,
        )
    with pytest.raises(RateLimitExceeded):
        submit_report(
            "1",
            "spam",
            "Extra",
            "en",
            "person@example.org",
            "192.0.2.8",
            now,
            dispatch=dispatch_message,
        )
    assert not RateLimitEvent.objects.filter(key_digest__contains="192.0.2.8").exists()


def test_confirmation_get_is_read_only_and_post_is_single_use(client: object) -> None:
    from django.test import Client

    assert isinstance(client, Client)
    published()
    now = timezone.now()
    token = submit_report(
        "1",
        "spam",
        "advertising",
        "en",
        "reporter@example.org",
        "192.0.2.9",
        now,
        dispatch=dispatch_message,
    )
    assert token is not None
    path = f"/en/report/confirm/{token}"
    assert client.get(path).status_code == 200
    assert not Notice.objects.exists()
    assert client.post(path).status_code == 200
    assert Notice.objects.count() == 1
    assert client.post(path).status_code == 400


def test_private_report_case_requires_authentication_and_hides_grounds_by_default() -> (
    None
):
    import pyotp
    from django.test import Client, override_settings
    from django.urls import reverse

    from backoffice.models import ModeratorCredential

    published()
    now = timezone.now()
    token = submit_report(
        "1",
        "spam",
        "private reported grounds",
        "en",
        "reporter@example.org",
        "192.0.2.10",
        now,
        dispatch=dispatch_message,
    )
    assert token is not None
    notice = confirm_report(token, now, dispatch=dispatch_message)
    moderator = ModeratorCredential.objects.create(
        name="custodian", totp_secret=pyotp.random_base32()
    )
    with override_settings(
        ROOT_URLCONF="backoffice.private_urls",
        SESSION_ENGINE="backoffice.session_backend",
    ):
        client = Client()
        case_url = reverse("backoffice:report-case", args=[notice.case_id])
        assert client.get(case_url).status_code == 302
        client.post(
            reverse("backoffice:login"),
            {"name": moderator.name, "code": pyotp.TOTP(moderator.totp_secret).now()},
        )
        listing = client.get(reverse("backoffice:queue"))
        assert f"Report case {notice.case_id}".encode() in listing.content
        detail = client.get(case_url)
        assert detail.status_code == 200
        assert b"private reported grounds" not in detail.content
        assert b"reporter@example.org" not in detail.content
        detail = client.post(case_url, {"action": "show-grounds"})
        assert b"private reported grounds" in detail.content
        assert b"reporter@example.org" in detail.content
