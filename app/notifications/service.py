"""Commit outcome intents with domain changes; serialize provider handoff."""

from datetime import datetime
from typing import Literal

from django.conf import settings
from django.core.mail import send_mail
from django.db import connection, transaction
from django.template import TemplateDoesNotExist
from django.template.loader import render_to_string
from django.utils import timezone

from core.models import Account, ModerationRecord
from notifications.models import OutcomeMessage

OutcomeTemplate = Literal["parental_expired_edit", "parental_expired_submission"]


def queue_outcome(
    account: Account, template: OutcomeTemplate, now: datetime
) -> OutcomeMessage:
    """Record an ordinary outcome inside the transaction that caused it.

    No testimony, parent address or bearer credential is copied into the queue.
    The locale is fixed from the account at decision time; account deletion
    nullifies the recipient, making a later delivery safely impossible.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("outcome messages must be queued in the outcome transaction")
    if account.locale not in {"en", "fr"} or template not in {
        "parental_expired_edit",
        "parental_expired_submission",
    }:
        raise ValueError("unsupported message locale or template")
    message = OutcomeMessage.objects.create(
        account=account, template=template, locale=account.locale, created_at=now
    )
    transaction.on_commit(
        lambda: deliver_one(timezone.now(), message_id=message.pk), robust=True
    )
    return message


def queue_moderation_statement(
    record: ModerationRecord, account: Account, now: datetime
) -> OutcomeMessage:
    """Record a decision email and its decision-time visibility atomically.

    The caller holds the testimony lock and owns the decision transaction. Only
    the existing contributor-facing decision record is referenced; no testimony
    body, private note or parent address is copied into the delivery queue.
    """
    from privacy_service.models import WithdrawalRequest

    if not connection.in_atomic_block:
        raise RuntimeError("moderation statements require the decision transaction")
    if account.locale not in {"en", "fr"} or record.testimony is None:
        raise ValueError("a recipient and testimony are required")
    testimony = record.testimony
    visible = (
        testimony.state == "published"
        and testimony.contributor_hiding is None
        and testimony.active_legal_hold_id is None
        and not WithdrawalRequest.objects.filter(
            testimony=testimony, blocked=True
        ).exists()
    )
    message = OutcomeMessage.objects.create(
        account=account,
        template="moderation_statement",
        locale=account.locale,
        created_at=now,
        moderation_record=record,
        public_at_decision=visible,
    )
    transaction.on_commit(
        lambda: deliver_one(timezone.now(), message_id=message.pk), robust=True
    )
    return message


def _finish(message_id: int, state: str, now: datetime) -> None:
    """Persist provider outcome and the corresponding decision evidence together."""
    with transaction.atomic():
        message = OutcomeMessage.objects.select_for_update().get(pk=message_id)
        if message.state != "claimed":
            raise RuntimeError("outcome claim changed during delivery")
        message.state = state
        message.completed_at = now
        message.save(update_fields=["state", "completed_at"])
        if message.moderation_record_id is not None:
            if state == "sent":
                ModerationRecord.objects.filter(
                    pk=message.moderation_record_id, statement_status="pending"
                ).update(statement_status="sent", statement_sent_at=now)
            elif state == "failed" and message.account_id is None:
                ModerationRecord.objects.filter(
                    pk=message.moderation_record_id, statement_status="pending"
                ).update(statement_status="unavailable")


def queue_notice_effects(notice: object, now: datetime) -> None:
    """Queue acknowledgement and urgent alert with the accepted notice transaction."""
    from reports.models import Notice

    if not connection.in_atomic_block or not isinstance(notice, Notice):
        raise RuntimeError("notice effects require the notice transaction")
    acknowledgement = None
    if notice.notifier_contact is not None:
        assert notice.reply_locale is not None
        acknowledgement = OutcomeMessage.objects.create(
            notice=notice,
            template="report_received",
            locale=notice.reply_locale,
            created_at=now,
        )
    if notice.priority == "urgent":
        alert = OutcomeMessage.objects.create(
            notice=notice,
            template="report_urgent_alert",
            locale="en",
            created_at=now,
        )
        transaction.on_commit(
            lambda: deliver_one(timezone.now(), message_id=alert.pk), robust=True
        )
    if acknowledgement is not None:
        transaction.on_commit(
            lambda: deliver_one(timezone.now(), message_id=acknowledgement.pk),
            robust=True,
        )


def deliver_one(
    now: datetime, *, message_id: int | None = None, urgent_notice_id: int | None = None
) -> str:
    """Durably claim one pending intent before provider handoff.

    A second worker cannot claim it concurrently. A process crash or provider
    exception after claiming may mean the provider accepted the message: do not
    resend automatically. The custodian must reconcile claimed/ambiguous items.
    A provider acknowledgement is not proof of receipt.
    """
    if connection.in_atomic_block:
        raise RuntimeError("delivery requires independent commits")
    with transaction.atomic():
        pending = OutcomeMessage.objects.select_for_update(skip_locked=True).filter(
            state="pending"
        )
        if message_id is not None:
            pending = pending.filter(pk=message_id)
        if urgent_notice_id is not None:
            pending = pending.filter(
                template="report_urgent_alert", notice_id=urgent_notice_id
            )
        from django.db.models import Case, IntegerField, Value, When

        message = pending.order_by(
            Case(
                When(template="report_urgent_alert", then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            ),
            "created_at",
            "pk",
        ).first()
        if message is None:
            return "empty"
        message.state = "claimed"
        message.claimed_at = now
        message.save(update_fields=["state", "claimed_at"])
        message_id = message.pk
    message = OutcomeMessage.objects.select_related(
        "account", "moderation_record", "notice"
    ).get(pk=message_id)
    recipient = message.account.email if message.account else None
    if message.template == "report_received":
        recipient = message.notice.notifier_contact if message.notice else None
    elif message.template == "report_urgent_alert":
        recipient = getattr(settings, "REPORT_URGENT_ALERT_EMAIL", "")
    if (
        message.template in {"report_received", "report_urgent_alert"}
        and message.notice is None
    ):
        _finish(message_id, "failed", timezone.now())
        return "failed"
    if not recipient:
        _finish(message_id, "failed", timezone.now())
        return "failed"
    if message.template == "moderation_statement" and message.moderation_record is None:
        _finish(message_id, "failed", timezone.now())
        return "failed"
    context = {
        "decision": message.moderation_record,
        "public_at_decision": message.public_at_decision,
        "notice": message.notice,
    }
    try:
        subject = render_to_string(
            f"notifications/mail/{message.template}/{message.locale}_subject.txt",
            context,
        ).strip()
        body = render_to_string(
            f"notifications/mail/{message.template}/{message.locale}_body.txt", context
        )
    except TemplateDoesNotExist:
        _finish(message_id, "failed", timezone.now())
        return "failed"
    try:
        delivered = send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient])
    except Exception:
        _finish(message_id, "ambiguous", timezone.now())
        return "ambiguous"
    if delivered != 1:
        _finish(message_id, "ambiguous", timezone.now())
        return "ambiguous"
    _finish(message_id, "sent", timezone.now())
    return "sent"
