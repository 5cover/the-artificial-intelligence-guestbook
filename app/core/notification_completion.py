"""Lifecycle-owned moderation statement completion."""

from datetime import datetime

from core.models import ModerationRecord


def lock_statement_target(record_id: int) -> ModerationRecord | None:
    return ModerationRecord.objects.select_for_update().filter(pk=record_id).first()


def complete_statement(
    record: ModerationRecord, state: str, occurred_at: datetime, account_id: int | None
) -> None:
    if record.statement_status != "pending":
        return
    if state == "sent":
        record.statement_status = "sent"
        record.statement_sent_at = occurred_at
        record.save(update_fields=["statement_status", "statement_sent_at"])
    elif state == "failed" and account_id is None:
        record.statement_status = "unavailable"
        record.save(update_fields=["statement_status"])
