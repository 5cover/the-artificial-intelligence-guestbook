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
    case = OperatorCase.objects.create(kind="service", opened_at=now)
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        template="parental_expired_edit",
        locale="en",
        state="failed",
        failure="transient",
        failure_reason="missing-template",
        attempts=attempts,
        created_at=now,
        completed_at=now,
        service_case=case,
    )
    CaseEvent.objects.create(
        case=case,
        at=now,
        job_name="notification-delivery",
        action="notification-delivery",
        rule_or_request=f"message:{message.pk}",
        outcome="failed",
    )
    return message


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
    assert message.state == "failed" and message.service_case_id is not None
    assert OperatorCase.objects.count() == 1
    assert CaseEvent.objects.count() == 1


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
    assert message.state == state and message.service_case_id is not None
    assert OperatorCase.objects.count() == 1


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


def test_missing_case_is_not_recreated_for_retry_or_later_completion() -> None:
    message = failed_message()
    assert message.service_case is not None
    message.service_case.delete()
    with pytest.raises(ValueError, match="case unavailable"):
        retry_transient(message.pk, "custodian", timezone.now(), 1)
    message.refresh_from_db()
    message.state = "claimed"
    message.attempts = 2
    message.save(update_fields=["state", "attempts"])
    with pytest.raises(RuntimeError, match="case history unavailable"):
        complete(message.pk, "sent", timezone.now())
    message.refresh_from_db()
    assert message.state == "claimed"
    assert not OperatorCase.objects.exists()


@pytest.mark.parametrize("deletion_first", [False, True])
@pytest.mark.parametrize("operation", ["complete", "retry"])
def test_guarded_case_deletion_and_notification_keep_lock_order(
    deletion_first: bool, operation: str
) -> None:
    from threading import Event

    from backoffice.cases import lock_notification_case
    from notifications.service import service_case_target

    message = failed_message()
    assert message.service_case_id is not None
    case_id = message.service_case_id
    if operation == "complete":
        message.state = "claimed"
        message.save(update_fields=["state"])
    first_locked = Event()
    second_started = Event()
    release = Event()

    def lock_case(target_id: int) -> OperatorCase | None:
        case = lock_notification_case(target_id)
        if not deletion_first:
            first_locked.set()
            assert release.wait(timeout=5)
        return case

    def read_case(message_id: int) -> int | None:
        result = service_case_target(message_id)
        if deletion_first:
            second_started.set()
        return result

    def perform() -> str:
        try:
            try:
                if operation == "complete":
                    complete(message.pk, "sent", timezone.now())
                else:
                    retry_transient(message.pk, "custodian", timezone.now(), 1)
            except RuntimeError as error:
                assert deletion_first and "case changed" in str(error)
                return "unresolved"
            return "applied"
        finally:
            connections.close_all()

    def delete_guarded() -> str:
        try:
            if not deletion_first:
                second_started.set()
            with transaction.atomic():
                case = OperatorCase.objects.select_for_update().get(pk=case_id)
                if deletion_first:
                    first_locked.set()
                    assert release.wait(timeout=5)
                case.delete()
            return "deleted"
        finally:
            connections.close_all()

    with (
        patch(
            "guestbook.notification_delivery.lock_notification_case",
            side_effect=lock_case,
        ),
        patch(
            "guestbook.notification_delivery.service_case_target", side_effect=read_case
        ),
        patch("guestbook.notification_delivery.dispatch_message"),
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        first = pool.submit(delete_guarded if deletion_first else perform)
        assert first_locked.wait(timeout=5)
        second = pool.submit(perform if deletion_first else delete_guarded)
        assert second_started.wait(timeout=5)
        release.set()
        assert first.result(timeout=8) == ("deleted" if deletion_first else "applied")
        assert second.result(timeout=8) == (
            "unresolved" if deletion_first else "deleted"
        )
    message.refresh_from_db()
    assert message.service_case_id is None
    if deletion_first:
        assert message.state == ("claimed" if operation == "complete" else "failed")


@pytest.mark.parametrize("operation", ["complete", "retry"])
def test_changed_case_target_rolls_back_without_outcome_or_dispatch(
    operation: str,
) -> None:
    from backoffice.cases import lock_notification_case

    message = failed_message()
    original_case_id = message.service_case_id
    replacement = OperatorCase.objects.create(kind="service", opened_at=timezone.now())
    if operation == "complete":
        message.state = "claimed"
        message.save(update_fields=["state"])

    def change_target(case_id: int) -> OperatorCase | None:
        case = lock_notification_case(case_id)
        OutcomeMessage.objects.filter(pk=message.pk).update(service_case=replacement)
        return case

    with (
        patch(
            "guestbook.notification_delivery.lock_notification_case",
            side_effect=change_target,
        ),
        patch("guestbook.notification_delivery.dispatch_message") as dispatch,
        pytest.raises(RuntimeError, match="case changed"),
    ):
        if operation == "complete":
            complete(message.pk, "sent", timezone.now())
        else:
            retry_transient(message.pk, "custodian", timezone.now(), 1)
    dispatch.assert_not_called()
    message.refresh_from_db()
    assert message.service_case_id == original_case_id
    assert message.state == ("claimed" if operation == "complete" else "failed")
    assert CaseEvent.objects.count() == 1


@pytest.mark.parametrize("attempts", [None, 1])
def test_pending_without_case_and_unknown_or_prior_attempt_never_sends(
    attempts: int | None,
) -> None:
    from accounts.notification_recipient import load_account_email
    from core.notification_content import load_moderation_content
    from notifications.service import deliver_one
    from reports.notification_content import load_notice_delivery

    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        template="parental_expired_edit",
        locale="en",
        attempts=attempts,
        created_at=timezone.now(),
    )
    with patch("notifications.service.send_mail") as send:
        result = deliver_one(
            timezone.now(),
            complete=complete,
            load_moderation_content=load_moderation_content,
            load_account_email=load_account_email,
            load_notice_delivery=load_notice_delivery,
            message_id=message.pk,
        )
    assert result == "blocked"
    send.assert_not_called()
    message.refresh_from_db()
    assert message.state == "pending" and message.attempts == attempts
    assert not OperatorCase.objects.exists()


def test_first_failure_case_creation_rolls_back_with_completion() -> None:
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        template="parental_expired_edit",
        locale="en",
        state="claimed",
        attempts=1,
        created_at=timezone.now(),
    )
    with (
        patch(
            "guestbook.notification_delivery.link_service_case",
            side_effect=RuntimeError("link failed"),
        ),
        pytest.raises(RuntimeError, match="link failed"),
    ):
        complete(
            message.pk, "failed", timezone.now(), None, "transient", "missing-template"
        )
    message.refresh_from_db()
    assert message.state == "claimed" and message.service_case_id is None
    assert not OperatorCase.objects.exists()
    assert not CaseEvent.objects.exists()
