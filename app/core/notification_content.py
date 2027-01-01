"""Lifecycle-owned contributor-facing moderation notice facts."""

from core.models import ModerationRecord
from notifications.contracts import ModerationNoticeFacts


def load_moderation_content(record_id: int) -> ModerationNoticeFacts | None:
    values = (
        ModerationRecord.objects.filter(pk=record_id)
        .values_list("decision", "reason", "effect_due_at")
        .first()
    )
    if values is None:
        return None
    return ModerationNoticeFacts(*values)
