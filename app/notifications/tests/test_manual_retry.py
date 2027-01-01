from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import pytest
from django.db import connections, transaction
from django.utils import timezone

from core.models import CaseEvent, OperatorCase
from guestbook.notification_delivery import complete, retry_transient
from notifications.models import OutcomeMessage

pytestmark = pytest.mark.django_db(transaction=True)


def failed_message(*, attempts: int | None = 1) -> OutcomeMessage:
    now = timezone.now()
    return OutcomeMessage.objects.create(
        recipient_kind="account",
        template="parental_expired_edit",
        locale="en",
        state="failed",
        failure="transient",
        failure_reason="missing-template",
        attempts=attempts,
        created_at=now,
        completed_at=now,
    )


def test_retry_records_failure_and_pending_action_on_same_service_case() -> None:
    message = failed_message()
    with patch("guestbook.notification_delivery.dispatch_message") as dispatch:
        retry_transient(message.pk, "custodian", timezone.now(), 1)
    dispatch.assert_called_once_with(message.pk)
    message.refresh_from_db()
    assert message.state == "pending" and message.failure is None
    assert message.service_case_id is not None
    case = OperatorCase.objects.get(pk=message.service_case_id)
    assert case.kind == "service" and case.state == "open"
    events = list(
        case.events.order_by("pk").values_list(
            "action", "outcome", "actor", "rule_or_request"
        )
    )
    assert events == [
        ("notification-delivery", "failed", None, f"message:{message.pk}"),
        ("notification-retry", "pending", "custodian", f"message:{message.pk}"),
    ]
    message.state = "claimed"
    message.save(update_fields=["state"])
    complete(message.pk, "sent", timezone.now())
    case.refresh_from_db()
    assert case.state == "closed"
    final_event = case.events.order_by("pk").last()
    assert final_event is not None and final_event.outcome == "succeeded"


def test_retry_rolls_back_message_case_event_and_dispatch() -> None:
    message = failed_message()
    with patch("guestbook.notification_delivery.dispatch_message") as dispatch:
        with pytest.raises(RuntimeError), transaction.atomic():
            retry_transient(message.pk, "custodian", timezone.now(), 1)
            raise RuntimeError("rollback")
    dispatch.assert_not_called()
    message.refresh_from_db()
    assert message.state == "failed" and message.service_case_id is None
    assert not OperatorCase.objects.exists()
    assert not CaseEvent.objects.exists()


@pytest.mark.parametrize(
    "state, failure, attempts",
    [
        ("claimed", None, 1),
        ("ambiguous", None, 1),
        ("failed", None, 1),
        ("failed", "transient", None),
        ("failed", "transient", 4),
        ("sent", None, 1),
    ],
)
def test_retry_rejects_uncertain_legacy_and_fourth_failures(
    state: str,
    failure: str | None,
    attempts: int | None,
) -> None:
    message = failed_message(attempts=attempts)
    message.state = state
    message.failure = failure
    message.save(update_fields=["state", "failure"])
    with pytest.raises(ValueError):
        retry_transient(message.pk, "custodian", timezone.now(), 1)
    message.refresh_from_db()
    assert message.state == state and message.service_case_id is None
    assert not OperatorCase.objects.exists()


def test_two_retries_schedule_only_one_attempt() -> None:
    message = failed_message()

    def retry() -> str:
        try:
            try:
                retry_transient(message.pk, "custodian", timezone.now(), 1)
            except ValueError:
                return "refused"
            return "scheduled"
        finally:
            connections.close_all()

    with patch("guestbook.notification_delivery.dispatch_message") as dispatch:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _n: retry(), range(2)))
    assert sorted(results) == ["refused", "scheduled"]
    dispatch.assert_called_once_with(message.pk)
    assert CaseEvent.objects.filter(action="notification-retry").count() == 1


def test_stale_click_cannot_retry_a_newly_failed_attempt() -> None:
    message = failed_message()

    def fail_again(message_id: int) -> None:
        OutcomeMessage.objects.filter(pk=message_id).update(
            state="failed",
            failure="transient",
            failure_reason="missing-template",
            attempts=2,
            completed_at=timezone.now(),
        )

    with patch(
        "guestbook.notification_delivery.dispatch_message", side_effect=fail_again
    ) as dispatch:
        retry_transient(message.pk, "custodian", timezone.now(), 1)
        with pytest.raises(ValueError, match="attempt changed"):
            retry_transient(message.pk, "custodian", timezone.now(), 1)
    dispatch.assert_called_once_with(message.pk)
