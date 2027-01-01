"""Plain facts accepted by notification rendering."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ModerationNoticeFacts:
    decision: str
    reason: str | None
    effect_due_at: datetime | None


@dataclass(frozen=True)
class NoticeDeliveryFacts:
    pk: int
    case_id: int
    testimony_public_id: str
    notifier_contact: str | None
