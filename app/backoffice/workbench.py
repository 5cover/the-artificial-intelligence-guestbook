"""Private session intentions, applied one domain operation at a time."""

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Literal, TypedDict, cast

from django.contrib.sessions.backends.base import SessionBase

from core.moderation import (
    cancel_scheduled_decision,
    register_appeal,
    return_candidate,
    schedule_refusal,
)


@dataclass(frozen=True)
class Intent:
    """An exact target and the reason or request reference the moderator entered."""

    action: Literal["return", "refuse", "appeal", "cancel"]
    testimony_id: int
    revision_id: int | None
    decision_id: int | None
    reason: str
    note: str | None = None
    received_at: str | None = None


class IntentData(TypedDict):
    action: Literal["return", "refuse", "appeal", "cancel"]
    testimony_id: int
    revision_id: int | None
    decision_id: int | None
    reason: str
    note: str | None
    received_at: str | None


_KEY = "moderator_workbench_tray"


def intentions(session: SessionBase) -> list[Intent]:
    """Load only server-created intentions, never moderator authority."""
    stored = cast(list[IntentData], session.get(_KEY, []))
    return [Intent(**item) for item in stored]


def stage(session: SessionBase, intention: Intent) -> None:
    """Stage a decision without changing the domain; session expiry discards it."""
    staged = intentions(session)
    if intention not in staged:
        staged.append(intention)
        session[_KEY] = [asdict(item) for item in staged]


def discard(session: SessionBase, index: int) -> None:
    staged = intentions(session)
    if index < 0 or index >= len(staged):
        raise ValueError("unknown staged action")
    del staged[index]
    session[_KEY] = [asdict(item) for item in staged]


def apply(intention: Intent, moderator: str, *, dispatch: Callable[[int], None]) -> str:
    """Apply exactly one intention; the caller authenticates each submission.

    Each named operation owns its transaction and checks the target again. No
    e-mail delivery or recovery-journal completion is inferred from this result.
    """
    if intention.action == "return":
        assert intention.revision_id is not None

        def no_hide(testimony_id: int, revision_id: int) -> None:
            raise AssertionError("ordinary return must not hide a baseline")

        return_candidate(
            intention.testimony_id,
            intention.revision_id,
            moderator,
            intention.reason,
            intention.note,
            hide_baseline=False,
            prepare_hide=no_hide,
            dispatch=dispatch,
        )
        return "Returned. A statement of reasons is pending."
    if intention.action == "refuse":
        assert intention.revision_id is not None
        record = schedule_refusal(
            intention.testimony_id,
            intention.revision_id,
            moderator,
            intention.reason,
            intention.note,
            dispatch=dispatch,
        )
        return f"Refusal scheduled for {record.effect_due_at}. A statement is pending; erasure is not complete."
    if intention.action == "appeal":
        assert intention.received_at is not None and intention.decision_id is not None
        case_id = register_appeal(
            intention.testimony_id,
            intention.decision_id,
            moderator,
            datetime.fromisoformat(intention.received_at),
            intention.reason,
        )
        return f"Review request registered as case {case_id}; the scheduled effect is suspended."
    assert intention.action == "cancel" and intention.decision_id is not None
    cancel_scheduled_decision(
        intention.testimony_id, intention.decision_id, moderator, intention.reason
    )
    return "Scheduled decision cancelled; the testimony can return to review."
