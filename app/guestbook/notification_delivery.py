"""Compose notification delivery and lifecycle completion."""

from datetime import datetime

from django.db import transaction
from django.utils import timezone

from accounts.notification_recipient import load_account_email
from backoffice.cases import lock_notification_case, notification_event
from core.notification_completion import complete_statement, lock_statement_target
from core.notification_content import load_moderation_content
from notifications.models import OutcomeMessage
from notifications.service import (
    completion_target,
    deliver_one,
    link_service_case,
    lock_claimed_completion,
    record_completion,
    reset_transient_for_retry,
    service_case_target,
)
from reports.notification_content import load_notice_delivery


def complete(
    message_id: int,
    state: str,
    occurred_at: datetime,
    withheld_reason: str | None = None,
    failure: str | None = None,
    failure_reason: str | None = None,
) -> None:
    with transaction.atomic():
        target_id = completion_target(message_id)
        case_id = service_case_target(message_id)
        target = lock_statement_target(target_id) if target_id is not None else None
        case = lock_notification_case(case_id) if case_id is not None else None
        message = lock_claimed_completion(message_id, target_id)
        if target_id is not None and target is None:
            raise RuntimeError("outcome target disappeared during delivery")
        if message.service_case_id != case_id or (case_id is not None and case is None):
            raise RuntimeError("notification case changed during delivery")
        if case is None and message.attempts != 1:
            raise RuntimeError("notification case history unavailable")
        record_completion(
            message, state, occurred_at, withheld_reason, failure, failure_reason
        )
        if failure == "transient" or message.service_case_id is not None:
            case_id = notification_event(
                case=case,
                message_id=message_id,
                at=occurred_at,
                action="notification-withheld"
                if state == "withheld"
                else "notification-delivery",
                outcome="failed"
                if state == "failed"
                else "succeeded"
                if state in {"sent", "withheld"}
                else "pending",
                actor=None,
                follow_up=failure_reason if state == "failed" else None,
                close=state in {"sent", "withheld"},
            )
            if message.service_case_id is None:
                link_service_case(message, case_id)
        if target is not None:
            complete_statement(target, state, occurred_at, withheld_reason)


@transaction.atomic
def retry_transient(
    message_id: int, actor: str, now: datetime, expected_attempts: int
) -> None:
    """Record one deliberate retry; ambiguous and legacy outcomes stay unresolved."""
    if not actor.strip() or len(actor) > 100:
        raise ValueError("operator is required")
    case_id = service_case_target(message_id)
    case = lock_notification_case(case_id) if case_id is not None else None
    message = OutcomeMessage.objects.select_for_update().get(pk=message_id)
    if message.service_case_id != case_id or (case_id is not None and case is None):
        raise RuntimeError("notification case changed during retry")
    if case is None:
        raise ValueError("notification case unavailable for retry")
    if message.attempts != expected_attempts:
        raise ValueError("notification attempt changed")
    reset_transient_for_retry(message)
    notification_event(
        case=case,
        message_id=message_id,
        at=now,
        action="notification-retry",
        outcome="pending",
        actor=actor,
    )
    transaction.on_commit(lambda: dispatch_message(message_id), robust=True)


def dispatch_message(message_id: int) -> None:
    deliver_one(
        timezone.now(),
        complete=complete,
        load_moderation_content=load_moderation_content,
        load_account_email=load_account_email,
        load_notice_delivery=load_notice_delivery,
        message_id=message_id,
    )


def deliver_pending() -> str:
    return deliver_one(
        timezone.now(),
        complete=complete,
        load_moderation_content=load_moderation_content,
        load_account_email=load_account_email,
        load_notice_delivery=load_notice_delivery,
    )
