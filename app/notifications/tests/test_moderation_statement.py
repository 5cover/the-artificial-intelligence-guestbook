from hashlib import sha256
from unittest.mock import patch

import pytest
from django.core import mail
from django.utils import timezone

from core.models import Account, ModerationRecord
from core.moderation import return_candidate
from core.operations import Submission, submit_testimony
from notifications.models import OutcomeMessage
from notifications.service import deliver_one
from privacy_service.models import EditionGate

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
    return return_candidate(
        testimony.pk,
        testimony.revisions.get().pk,
        "moderator",
        "Rule 1: Clarify this.",
        "Private moderator note",
        hide_baseline=False,
        prepare_hide=lambda _t, _r: None,
    )


def test_decision_and_message_commit_and_delivery_marks_statement_sent() -> None:
    record = decide()
    message = OutcomeMessage.objects.get(moderation_record=record)
    assert message.state == "pending"
    assert message.public_at_decision is False
    assert deliver_one(timezone.now()) == "sent"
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
    record = decide()
    with patch("notifications.service.send_mail", side_effect=OSError("uncertain")):
        assert deliver_one(timezone.now()) == "ambiguous"
    record.refresh_from_db()
    assert record.statement_status == "pending"
    assert record.statement_sent_at is None
    assert OutcomeMessage.objects.get(moderation_record=record).state == "ambiguous"
    assert deliver_one(timezone.now()) == "empty"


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
        approve_candidate(testimony.pk, revision.pk, "moderator", fail)
    assert not OutcomeMessage.objects.exists()
    assert not ModerationRecord.objects.exists()
    approve_candidate(
        testimony.pk,
        revision.pk,
        "moderator",
        lambda _t, _r: "1",
        lambda _t, _r, n: n + 1,
    )
    record = ModerationRecord.objects.get(revision=revision)
    assert (
        OutcomeMessage.objects.get(moderation_record=record).public_at_decision is True
    )
