from hashlib import sha256
from unittest.mock import patch

import pytest
from django.core import mail
from django.utils import timezone

from accounts.notification_recipient import load_account_email
from core.models import Account, ModerationRecord, Revision
from core.moderation import return_candidate
from core.notification_content import load_moderation_content
from core.operations import Submission, confirm_parental_authorization, submit_testimony
from guestbook.notification_delivery import complete, dispatch_message
from notifications.models import OutcomeMessage
from notifications.service import deliver_one
from privacy_service.models import EditionGate
from reports.notification_content import load_notice_delivery

pytestmark = pytest.mark.django_db(transaction=True)


def decide() -> ModerationRecord:
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="child@example.org", locale="en")
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="Private body",
            language="en",
            age_band="under-16",
            locale="en",
            parent_email="parent@example.org",
            parent_token_hash=sha256(b"request").hexdigest(),
        ),
    )
    confirm_parental_authorization(
        testimony.pk,
        testimony.revisions.get().pk,
        "request",
        sha256(b"withdrawal").hexdigest(),
        lambda _t, _r: "1",
    )
    return return_candidate(
        testimony.pk,
        testimony.revisions.get().pk,
        "moderator",
        "Rule 1: Clarify this.",
        "Private moderator note",
        hide_baseline=False,
        prepare_hide=lambda _t, _r: None,
        dispatch=dispatch_message,
    )


def test_decision_and_message_commit_and_delivery_marks_statement_sent() -> None:
    record = decide()
    message = OutcomeMessage.objects.get(moderation_record=record)
    assert message.state == "sent"
    assert message.public_at_decision is False
    record.refresh_from_db()
    assert record.statement_status == "sent"
    assert record.statement_sent_at is not None
    assert len(mail.outbox) == 1
    body = mail.outbox[0].body
    assert "Rule 1: Clarify this." in body
    assert "Private body" not in body
    assert "Private moderator note" not in body
    assert "not visible" in body


def test_ambiguous_handoff_never_marks_statement_sent_or_retries() -> None:
    with patch("notifications.service.send_mail", side_effect=OSError("uncertain")):
        record = decide()
    record.refresh_from_db()
    assert record.statement_status == "pending"
    assert record.statement_sent_at is None
    assert OutcomeMessage.objects.get(moderation_record=record).state == "ambiguous"
    assert (
        deliver_one(
            timezone.now(),
            complete=complete,
            load_moderation_content=load_moderation_content,
            load_account_email=load_account_email,
            load_notice_delivery=load_notice_delivery,
        )
        == "empty"
    )


def test_approval_queues_statement_only_after_successful_publication() -> None:
    from core.operations import approve_candidate

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="writer@example.org", locale="en")
    testimony = submit_testimony(
        account.pk,
        Submission("A testimony", "en", "16-or-over", "en"),
    )
    revision = testimony.revisions.get()

    def fail(_testimony: int, _revision: int) -> str:
        raise OSError("journal unavailable")

    with pytest.raises(OSError, match="journal unavailable"):
        approve_candidate(
            testimony.pk, revision.pk, "moderator", fail, dispatch=dispatch_message
        )
    assert not OutcomeMessage.objects.exists()
    assert not ModerationRecord.objects.exists()
    approve_candidate(
        testimony.pk,
        revision.pk,
        "moderator",
        lambda _t, _r: "1",
        lambda _t, _r, n: n + 1,
        dispatch=dispatch_message,
    )
    record = ModerationRecord.objects.get(revision=revision)
    assert (
        OutcomeMessage.objects.get(moderation_record=record).public_at_decision is True
    )


def test_statement_keeps_decision_time_visibility_after_later_hide() -> None:
    from core.operations import approve_candidate

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="writer@example.org", locale="en")
    testimony = submit_testimony(
        account.pk, Submission("A testimony", "en", "16-or-over", "en")
    )
    revision = testimony.revisions.get()
    with patch("notifications.service.send_mail", side_effect=OSError("uncertain")):
        approve_candidate(
            testimony.pk,
            revision.pk,
            "moderator",
            lambda _t, _r: "1",
            lambda _t, _r, n: n + 1,
            dispatch=dispatch_message,
        )
    message = OutcomeMessage.objects.get(moderation_record__revision=revision)
    assert message.public_at_decision is True
    testimony.refresh_from_db()
    testimony.contributor_hiding = "until-approved"
    testimony.save(update_fields=["contributor_hiding"])
    message.refresh_from_db()
    assert message.public_at_decision is True
    assert message.state == "ambiguous"


def test_enqueue_failure_rolls_back_moderation_decision() -> None:
    with patch(
        "notifications.service.queue_moderation_statement",
        side_effect=OSError("queue unavailable"),
    ):
        with pytest.raises(OSError, match="queue unavailable"):
            decide()
    assert not ModerationRecord.objects.exists()
    assert not OutcomeMessage.objects.exists()
    assert Revision.objects.get().state == "pending"
    assert not mail.outbox


def test_completion_failure_after_provider_acceptance_leaves_claim_unresolved() -> None:
    with patch(
        "guestbook.notification_delivery.complete_statement",
        side_effect=RuntimeError("completion unavailable"),
    ):
        record = decide()
    record.refresh_from_db()
    message = OutcomeMessage.objects.get(moderation_record=record)
    assert len(mail.outbox) == 1
    assert message.state == "claimed"
    assert message.completed_at is None
    assert record.statement_status == "pending"
    assert record.statement_sent_at is None
    assert (
        deliver_one(
            timezone.now(),
            complete=complete,
            load_moderation_content=load_moderation_content,
            load_account_email=load_account_email,
            load_notice_delivery=load_notice_delivery,
        )
        == "empty"
    )


def test_completion_does_not_recreate_a_deleted_moderation_record() -> None:
    from guestbook.notification_delivery import complete as complete_delivery

    account = Account.objects.create(email="recipient@example.org", locale="en")
    record = ModerationRecord.objects.create(
        decision="return", actor="moderator", decided_at=timezone.now()
    )
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        account=account,
        moderation_record=record,
        template="moderation_statement",
        locale="en",
        state="claimed",
        attempts=1,
        created_at=timezone.now(),
    )
    record.delete()
    complete_delivery(message.pk, "sent", timezone.now())
    message.refresh_from_db()
    assert message.state == "sent"
    assert message.moderation_record_id is None
    assert not ModerationRecord.objects.exists()


def test_changed_completion_target_rolls_back_notification_evidence() -> None:
    from guestbook.notification_delivery import complete as complete_delivery

    account = Account.objects.create(email="recipient@example.org", locale="en")
    record = ModerationRecord.objects.create(
        decision="return", actor="moderator", decided_at=timezone.now()
    )
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        account=account,
        moderation_record=record,
        template="moderation_statement",
        locale="en",
        state="claimed",
        attempts=1,
        created_at=timezone.now(),
    )

    def replace_target(record_id: int) -> ModerationRecord:
        target = ModerationRecord.objects.select_for_update().get(pk=record_id)
        OutcomeMessage.objects.filter(pk=message.pk).update(moderation_record=None)
        return target

    with patch(
        "guestbook.notification_delivery.lock_statement_target",
        side_effect=replace_target,
    ):
        with pytest.raises(RuntimeError, match="target changed"):
            complete_delivery(message.pk, "sent", timezone.now())
    message.refresh_from_db()
    record.refresh_from_db()
    assert message.state == "claimed"
    assert message.moderation_record_id == record.pk
    assert record.statement_status == "pending"


def test_sender_uses_only_the_supplied_moderation_content() -> None:
    from notifications.contracts import ModerationNoticeFacts

    account = Account.objects.create(email="recipient@example.org", locale="en")
    record = ModerationRecord.objects.create(
        decision="return",
        actor="moderator",
        decided_at=timezone.now(),
        reason="Original reason",
        note="Private note",
    )
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        account=account,
        moderation_record=record,
        template="moderation_statement",
        locale="en",
        public_at_decision=False,
        created_at=timezone.now(),
    )
    seen: list[int] = []

    def content(record_id: int) -> ModerationNoticeFacts:
        seen.append(record_id)
        return ModerationNoticeFacts("return", "Supplied reason", None)

    assert (
        deliver_one(
            timezone.now(),
            complete=complete,
            load_moderation_content=content,
            load_account_email=load_account_email,
            load_notice_delivery=load_notice_delivery,
            message_id=message.pk,
        )
        == "sent"
    )
    assert seen == [record.pk]
    assert "Supplied reason" in mail.outbox[0].body
    assert "Original reason" not in mail.outbox[0].body
    assert "Private note" not in mail.outbox[0].body


def test_missing_moderation_content_is_not_recreated_or_sent() -> None:
    account = Account.objects.create(email="recipient@example.org", locale="en")
    record = ModerationRecord.objects.create(
        decision="return", actor="moderator", decided_at=timezone.now()
    )
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        account=account,
        moderation_record=record,
        template="moderation_statement",
        locale="en",
        public_at_decision=False,
        created_at=timezone.now(),
    )
    assert (
        deliver_one(
            timezone.now(),
            complete=complete,
            load_moderation_content=lambda _record_id: None,
            load_account_email=load_account_email,
            load_notice_delivery=load_notice_delivery,
            message_id=message.pk,
        )
        == "failed"
    )
    message.refresh_from_db()
    assert message.state == "failed"
    assert not mail.outbox


@pytest.mark.parametrize("deletion_first", [False, True])
def test_guarded_deletion_and_completion_keep_their_lock_order(
    deletion_first: bool,
) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from django.db import connections, transaction

    from core.notification_completion import lock_statement_target
    from notifications.service import completion_target

    account = Account.objects.create(email="recipient@example.org", locale="en")
    record = ModerationRecord.objects.create(
        decision="return", actor="moderator", decided_at=timezone.now()
    )
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        account=account,
        moderation_record=record,
        template="moderation_statement",
        locale="en",
        state="claimed",
        attempts=1,
        created_at=timezone.now(),
    )
    first_locked = Event()
    second_started = Event()
    release_first = Event()

    def lock_for_completion(record_id: int) -> ModerationRecord | None:
        target = lock_statement_target(record_id)
        if not deletion_first:
            first_locked.set()
            assert release_first.wait(timeout=5)
        return target

    def read_completion_target(message_id: int) -> int | None:
        target_id = completion_target(message_id)
        if deletion_first:
            second_started.set()
        return target_id

    def finish() -> str:
        try:
            try:
                complete(message.pk, "sent", timezone.now())
            except RuntimeError as error:
                assert deletion_first and "target changed" in str(error)
                return "unresolved"
            return "sent"
        finally:
            connections.close_all()

    def delete_guarded() -> None:
        try:
            with transaction.atomic():
                if not deletion_first:
                    second_started.set()
                target = ModerationRecord.objects.select_for_update().get(pk=record.pk)
                if deletion_first:
                    first_locked.set()
                    assert release_first.wait(timeout=5)
                target.delete()
        finally:
            connections.close_all()

    with (
        patch(
            "guestbook.notification_delivery.lock_statement_target",
            side_effect=lock_for_completion,
        ),
        patch(
            "guestbook.notification_delivery.completion_target",
            side_effect=read_completion_target,
        ),
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        first = pool.submit(delete_guarded if deletion_first else finish)
        assert first_locked.wait(timeout=5)
        second = pool.submit(finish if deletion_first else delete_guarded)
        assert second_started.wait(timeout=5)
        release_first.set()
        first_result = first.result(timeout=8)
        second_result = second.result(timeout=8)

    assert (second_result if deletion_first else first_result) == (
        "unresolved" if deletion_first else "sent"
    )
    message.refresh_from_db()
    assert message.moderation_record_id is None
    assert message.state == ("claimed" if deletion_first else "sent")
    assert not ModerationRecord.objects.exists()
