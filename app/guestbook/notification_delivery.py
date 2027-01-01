"""Compose notification delivery and lifecycle completion."""

from datetime import datetime

from django.db import transaction
from django.utils import timezone

from accounts.notification_recipient import load_account_email
from core.notification_completion import complete_statement, lock_statement_target
from core.notification_content import load_moderation_content
from notifications.service import (
    completion_target,
    deliver_one,
    lock_claimed_completion,
    record_completion,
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
        target = lock_statement_target(target_id) if target_id is not None else None
        message = lock_claimed_completion(message_id, target_id)
        if target_id is not None and target is None:
            raise RuntimeError("outcome target disappeared during delivery")
        record_completion(
            message, state, occurred_at, withheld_reason, failure, failure_reason
        )
        if target is not None:
            complete_statement(target, state, occurred_at, withheld_reason)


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
