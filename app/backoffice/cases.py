"""Case-record operations used by domain owners, separate from action dispatch.

Report and review operations require the caller's transaction and testimony
lock. Notification operations require the caller's transaction and lock an
existing service case before its outbox message; a new case and message link
commit together. All writes roll back with the caller's transaction.
"""

from collections.abc import Iterable
from datetime import datetime

from django.db import connection

from core.models import CaseEvent, OperatorCase


def _require_transaction() -> None:
    if not connection.in_atomic_block:
        raise RuntimeError("case operations require the caller's transaction")


def lock_notification_case(case_id: int) -> OperatorCase | None:
    """Lock an existing service case before its notification message."""
    _require_transaction()
    return (
        OperatorCase.objects.select_for_update()
        .filter(pk=case_id, kind="service")
        .first()
    )


def notification_event(
    *,
    case: OperatorCase | None,
    message_id: int,
    at: datetime,
    action: str,
    outcome: str,
    actor: str | None,
    follow_up: str | None = None,
    close: bool = False,
) -> int:
    """Append under a previously locked case, or create a case in this transaction."""
    _require_transaction()
    if case is None:
        case = OperatorCase.objects.create(kind="service", opened_at=at)
    else:
        if case.state == "closed":
            raise RuntimeError("notification case is closed")
    CaseEvent.objects.create(
        case=case,
        at=at,
        actor=actor,
        job_name=None if actor else "notification-delivery",
        action=action,
        rule_or_request=f"message:{message_id}",
        outcome=outcome,
        follow_up=follow_up,
    )
    if close:
        case.state = "closed"
        case.closed_at = at
        case.save(update_fields=["state", "closed_at"])
    return case.pk


def report_case(
    *,
    testimony_id: int,
    public_id: str | None,
    received_at: datetime,
    deadline: datetime,
    matching_case_ids: Iterable[int],
) -> int:
    """Find an open case for these matching notices, or open a report case.

    Reporting owns which notices match; case records own whether their cases
    remain open, target this testimony, and need an earlier deadline.
    """
    _require_transaction()
    case = (
        OperatorCase.objects.filter(
            pk__in=matching_case_ids,
            kind="report",
            target_testimony_id=testimony_id,
            state__in=["open", "waiting"],
        )
        .order_by("pk")
        .first()
    )
    if case is None:
        case = OperatorCase.objects.create(
            kind="report",
            target_testimony_id=testimony_id,
            target_public_id=public_id,
            opened_at=received_at,
            deadline_at=deadline,
        )
    elif case.deadline_at is None or deadline < case.deadline_at:
        case.deadline_at = deadline
        case.save(update_fields=["deadline_at"])
    return case.pk


def register_review_request(
    *,
    testimony_id: int,
    public_id: str | None,
    revision_id: int | None,
    received_at: datetime,
    recorded_at: datetime,
    actor: str,
    reference: str,
) -> OperatorCase:
    """Open an appeal and append its receipt event in the caller's transaction."""
    _require_transaction()
    case = OperatorCase.objects.create(
        kind="appeal",
        target_testimony_id=testimony_id,
        target_public_id=public_id,
        opened_at=received_at,
    )
    CaseEvent.objects.create(
        case=case,
        at=recorded_at,
        actor=actor,
        action="register-review-request",
        target_revision_id=revision_id,
        rule_or_request=reference,
        outcome="succeeded",
    )
    return case


def review_request_pending(testimony_id: int) -> bool:
    """Report whether an open review request protects this testimony."""
    _require_transaction()
    return OperatorCase.objects.filter(
        kind="appeal", target_testimony_id=testimony_id, state__in=["open", "waiting"]
    ).exists()


def close_review_requests(
    *,
    testimony_id: int,
    public_id: str | None,
    revision_id: int | None,
    at: datetime,
    actor: str,
    reason: str,
) -> None:
    """Record cancellation and close appeals, or create a moderation case."""
    _require_transaction()
    cases = list(
        OperatorCase.objects.filter(
            kind="appeal",
            target_testimony_id=testimony_id,
            state__in=["open", "waiting"],
        )
    )
    if not cases:
        cases.append(
            OperatorCase.objects.create(
                kind="moderation",
                target_testimony_id=testimony_id,
                target_public_id=public_id,
                opened_at=at,
            )
        )
    for case in cases:
        CaseEvent.objects.create(
            case=case,
            at=at,
            actor=actor,
            action="cancel-scheduled-decision",
            target_revision_id=revision_id,
            rule_or_request=reason,
            outcome="succeeded",
        )
        case.state = "closed"
        case.closed_at = at
        case.save(update_fields=["state", "closed_at"])
