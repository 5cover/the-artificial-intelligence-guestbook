"""Commit outcome intents with domain changes; serialize provider handoff."""

from collections.abc import Callable
from datetime import datetime
from typing import Literal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import connection, transaction
from django.template import TemplateDoesNotExist
from django.template.loader import render_to_string
from django.utils import timezone

from notifications.contracts import ModerationNoticeFacts, NoticeDeliveryFacts
from notifications.models import OutcomeMessage

OutcomeTemplate = Literal["parental_expired_edit", "parental_expired_submission"]


def queue_outcome(
    account_id: int,
    locale: str,
    template: OutcomeTemplate,
    now: datetime,
    *,
    dispatch: Callable[[int], None],
) -> OutcomeMessage:
    """Record an ordinary outcome inside the transaction that caused it.

    No testimony, parent address or bearer credential is copied into the queue.
    The locale is fixed from the account at decision time; account deletion
    nullifies the recipient, making a later delivery safely impossible.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("outcome messages must be queued in the outcome transaction")
    if locale not in {"en", "fr"} or template not in {
        "parental_expired_edit",
        "parental_expired_submission",
    }:
        raise ValueError("unsupported message locale or template")
    message = OutcomeMessage.objects.create(
        account_id=account_id,
        recipient_kind="account",
        template=template,
        locale=locale,
        created_at=now,
    )
    transaction.on_commit(lambda: dispatch(message.pk), robust=True)
    return message


def queue_moderation_statement(
    record_id: int,
    account_id: int,
    locale: str,
    now: datetime,
    *,
    visible_at_decision: bool,
    dispatch: Callable[[int], None],
) -> OutcomeMessage:
    """Record a decision email and its decision-time visibility atomically.

    The caller holds the testimony lock and owns the decision transaction. Only
    the existing contributor-facing decision record is referenced; no testimony
    body, private note or parent address is copied into the delivery queue.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("moderation statements require the decision transaction")
    if locale not in {"en", "fr"}:
        raise ValueError("unsupported message locale")
    message = OutcomeMessage.objects.create(
        account_id=account_id,
        recipient_kind="account",
        template="moderation_statement",
        locale=locale,
        created_at=now,
        moderation_record_id=record_id,
        public_at_decision=visible_at_decision,
    )
    transaction.on_commit(lambda: dispatch(message.pk), robust=True)
    return message


def completion_target(message_id: int) -> int | None:
    return OutcomeMessage.objects.values_list("moderation_record_id", flat=True).get(
        pk=message_id
    )


def service_case_target(message_id: int) -> int | None:
    return OutcomeMessage.objects.values_list("service_case_id", flat=True).get(
        pk=message_id
    )


def lock_claimed_completion(
    message_id: int, expected_target: int | None
) -> OutcomeMessage:
    message = OutcomeMessage.objects.select_for_update().get(pk=message_id)
    if message.state != "claimed":
        raise RuntimeError("outcome claim changed during delivery")
    if message.moderation_record_id != expected_target:
        raise RuntimeError("outcome target changed during delivery")
    return message


def record_completion(
    message: OutcomeMessage,
    state: str,
    now: datetime,
    withheld_reason: str | None,
    failure: str | None,
    failure_reason: str | None,
) -> None:
    message.state = state
    message.completed_at = now
    message.withheld_reason = withheld_reason
    message.failure = failure
    message.failure_reason = failure_reason
    message.save(
        update_fields=[
            "state",
            "completed_at",
            "withheld_reason",
            "failure",
            "failure_reason",
        ]
    )


def link_service_case(message: OutcomeMessage, case_id: int) -> None:
    message.service_case_id = case_id
    message.save(update_fields=["service_case"])


def reset_transient_for_retry(message: OutcomeMessage) -> None:
    if (
        message.state != "failed"
        or message.failure != "transient"
        or message.attempts is None
        or message.attempts < 1
        or message.attempts >= 4
    ):
        raise ValueError("notification cannot be retried here")
    message.state = "pending"
    message.failure = None
    message.failure_reason = None
    message.completed_at = None
    message.claimed_at = None
    message.save(
        update_fields=[
            "state",
            "failure",
            "failure_reason",
            "completed_at",
            "claimed_at",
        ]
    )


def queue_notice_effects(
    notice_id: int,
    now: datetime,
    *,
    has_contact: bool,
    reply_locale: str | None,
    urgent: bool,
    dispatch: Callable[[int], None],
) -> None:
    """Queue acknowledgement and urgent alert with the accepted notice transaction."""
    if not connection.in_atomic_block:
        raise RuntimeError("notice effects require the notice transaction")
    acknowledgement = None
    if has_contact:
        assert reply_locale is not None
        acknowledgement = OutcomeMessage.objects.create(
            notice_id=notice_id,
            recipient_kind="reporter",
            template="report_received",
            locale=reply_locale,
            created_at=now,
        )
    if urgent:
        alert = OutcomeMessage.objects.create(
            notice_id=notice_id,
            recipient_kind="custodian",
            template="report_urgent_alert",
            locale="en",
            created_at=now,
        )
        transaction.on_commit(lambda: dispatch(alert.pk), robust=True)
    if acknowledgement is not None:
        transaction.on_commit(
            lambda: dispatch(acknowledgement.pk),
            robust=True,
        )


def deliver_one(
    now: datetime,
    *,
    complete: Callable[[int, str, datetime, str | None, str | None, str | None], None],
    load_moderation_content: Callable[[int], ModerationNoticeFacts | None],
    load_account_email: Callable[[int], str | None],
    load_notice_delivery: Callable[[int], NoticeDeliveryFacts | None],
    message_id: int | None = None,
    urgent_notice_id: int | None = None,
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
        if message.service_case_id is None and message.attempts != 0:
            return "blocked"
        message.state = "claimed"
        message.claimed_at = now
        if message.attempts is not None:
            message.attempts += 1
        message.save(update_fields=["state", "claimed_at", "attempts"])
        message_id = message.pk
    message = OutcomeMessage.objects.get(pk=message_id)
    notice = None
    recipient = None
    if message.recipient_kind == "account":
        if message.account_id is not None:
            recipient = load_account_email(message.account_id)
        if recipient is None:
            complete(
                message_id, "withheld", timezone.now(), "recipient-erased", None, None
            )
            return "withheld"
    elif message.recipient_kind in {"reporter", "custodian"}:
        if message.notice_id is not None:
            notice = load_notice_delivery(message.notice_id)
        if notice is None:
            if message.recipient_kind == "reporter":
                complete(
                    message_id,
                    "withheld",
                    timezone.now(),
                    "recipient-erased",
                    None,
                    None,
                )
                return "withheld"
            complete(
                message_id,
                "failed",
                timezone.now(),
                None,
                None,
                "missing-notice",
            )
            return "failed"
    if message.recipient_kind == "reporter":
        assert notice is not None
        recipient = notice.notifier_contact
    elif message.recipient_kind == "custodian":
        recipient = getattr(settings, "REPORT_URGENT_ALERT_EMAIL", "")
    else:
        assert message.recipient_kind == "account"
    try:
        validate_email(recipient)
    except ValidationError:
        if message.recipient_kind == "custodian":
            complete(
                message_id,
                "failed",
                timezone.now(),
                None,
                "transient",
                "invalid-custodian",
            )
            return "failed"
        complete(message_id, "withheld", timezone.now(), "no-contact", None, None)
        return "withheld"
    assert recipient is not None
    decision = None
    if message.template == "moderation_statement":
        if message.moderation_record_id is not None:
            decision = load_moderation_content(message.moderation_record_id)
        if decision is None:
            complete(
                message_id,
                "failed",
                timezone.now(),
                None,
                None,
                "missing-content",
            )
            return "failed"
    context = {
        "decision": decision,
        "public_at_decision": message.public_at_decision,
        "notice": notice,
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
        complete(
            message_id, "failed", timezone.now(), None, "transient", "missing-template"
        )
        return "failed"
    try:
        delivered = send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient])
    except Exception:
        complete(message_id, "ambiguous", timezone.now(), None, None, None)
        return "ambiguous"
    if delivered != 1:
        complete(message_id, "ambiguous", timezone.now(), None, None, None)
        return "ambiguous"
    complete(message_id, "sent", timezone.now(), None, None, None)
    return "sent"
