from collections.abc import Iterator
from hashlib import sha256

import pyotp
import pytest
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from backoffice.models import ModeratorCredential
from core.models import Account, ModerationRecord, Revision
from core.operations import Submission, confirm_parental_authorization, submit_testimony
from privacy_service.models import EditionGate

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def private_urls() -> Iterator[None]:
    with override_settings(
        ROOT_URLCONF="backoffice.private_urls",
        SESSION_ENGINE="backoffice.session_backend",
    ):
        yield


def signed_in(client: Client) -> None:
    moderator = ModeratorCredential.objects.create(
        name="custodian", totp_secret=pyotp.random_base32()
    )
    response = client.post(
        reverse("backoffice:login"),
        {"name": moderator.name, "code": pyotp.TOTP(moderator.totp_secret).now()},
    )
    assert response.status_code == 302


def candidate(*, confirmed: bool = True) -> Revision:
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="child@example.org")
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="<script>unsafe</script> testimony",
            language="en",
            age_band="under-16",
            locale="en",
            parent_email="parent@example.org",
            parent_token_hash=sha256(b"request").hexdigest(),
        ),
    )
    revision = testimony.revisions.get()
    if confirmed:
        confirm_parental_authorization(
            testimony.pk,
            revision.pk,
            "request",
            sha256(b"withdrawal").hexdigest(),
            lambda _t, _r: "1",
        )
    return revision


def test_unconfirmed_candidate_is_hidden_until_parent_confirms(client: Client) -> None:
    revision = candidate(confirmed=False)
    signed_in(client)
    candidate_url = reverse("backoffice:candidate", args=[revision.pk])
    assert candidate_url.encode() not in client.get(reverse("backoffice:queue")).content
    assert (
        client.get(reverse("backoffice:candidate", args=[revision.pk])).status_code
        == 404
    )
    confirm_parental_authorization(
        revision.testimony_id,
        revision.pk,
        "request",
        sha256(b"withdrawal").hexdigest(),
        lambda _t, _r: "1",
    )
    assert (
        client.get(reverse("backoffice:candidate", args=[revision.pk])).status_code
        == 200
    )
    assert candidate_url.encode() in client.get(reverse("backoffice:queue")).content


def test_stage_then_apply_return_with_authenticated_session(client: Client) -> None:
    revision = candidate()
    signed_in(client)
    response = client.get(reverse("backoffice:candidate", args=[revision.pk]))
    assert response.status_code == 200
    assert b"&lt;script&gt;" in response.content
    assert b"<script>unsafe</script>" not in response.content
    response = client.post(
        reverse("backoffice:candidate", args=[revision.pk]),
        {
            "action": "return",
            "reason": "Rule 1: Please clarify.",
            "note": "",
        },
    )
    assert response.status_code == 302
    revision.refresh_from_db()
    assert revision.state == "pending"
    assert not ModerationRecord.objects.exists()
    response = client.post(
        reverse("backoffice:tray"), {"index": 0, "operation": "apply"}
    )
    assert response.status_code == 200
    assert b"statement of reasons is pending" in response.content
    revision.refresh_from_db()
    assert revision.state == "returned"
    assert (
        ModerationRecord.objects.get(revision=revision).reason
        == "Rule 1: Please clarify."
    )


def test_stale_staged_action_does_not_decide_new_candidate(client: Client) -> None:
    revision = candidate()
    signed_in(client)
    client.post(
        reverse("backoffice:candidate", args=[revision.pk]),
        {
            "action": "return",
            "reason": "Rule 1",
            "note": "",
        },
    )
    replacement = Revision.objects.create(
        testimony=revision.testimony,
        sequence=2,
        body="new",
        language="en",
        submitted_at=timezone.now(),
    )
    response = client.post(
        reverse("backoffice:tray"), {"index": 0, "operation": "apply"}
    )
    assert b"Not applied: stale candidate" in response.content
    assert b"Rule 1" in response.content
    replacement.refresh_from_db()
    assert replacement.state == "pending"
    assert not ModerationRecord.objects.exists()


def test_schedule_refusal_and_stage_appeal(client: Client) -> None:
    revision = candidate()
    signed_in(client)
    client.post(
        reverse("backoffice:candidate", args=[revision.pk]),
        {
            "action": "refuse",
            "reason": "Rule 1",
            "note": "",
        },
    )
    response = client.post(
        reverse("backoffice:tray"), {"index": 0, "operation": "apply"}
    )
    assert b"erasure is not complete" in response.content
    decision = ModerationRecord.objects.get(revision=revision)
    assert decision.state == "scheduled"
    response = client.post(
        reverse("backoffice:scheduled", args=[decision.pk]),
        {
            "action": "appeal",
            "reason": "Request 42",
            "received_at": timezone.now().isoformat(),
        },
    )
    assert response.status_code == 302
    response = client.post(
        reverse("backoffice:tray"), {"index": 0, "operation": "apply"}
    )
    assert b"scheduled effect is suspended" in response.content
    assert revision.testimony.operator_cases.get(kind="appeal").state == "open"


def test_inactive_session_cannot_stage_or_apply(client: Client) -> None:
    revision = candidate()
    signed_in(client)
    moderator = ModeratorCredential.objects.get(name="custodian")
    moderator.active = False
    moderator.save(update_fields=["active"])
    assert (
        client.post(
            reverse("backoffice:candidate", args=[revision.pk]),
            {
                "action": "return",
                "reason": "Rule 1",
                "note": "",
            },
        ).status_code
        == 302
    )
    assert (
        client.post(
            reverse("backoffice:tray"), {"index": 0, "operation": "apply"}
        ).status_code
        == 302
    )
    assert not ModerationRecord.objects.exists()


def test_notification_retry_requires_private_session_and_records_operator(
    client: Client,
) -> None:
    from unittest.mock import patch

    from core.models import CaseEvent, OperatorCase
    from notifications.models import OutcomeMessage

    now = timezone.now()
    case = OperatorCase.objects.create(kind="service", opened_at=now)
    message = OutcomeMessage.objects.create(
        recipient_kind="account",
        template="parental_expired_edit",
        locale="en",
        state="failed",
        failure="transient",
        failure_reason="missing-template",
        attempts=1,
        created_at=now,
        completed_at=now,
        service_case=case,
    )
    retry_url = reverse("backoffice:retry-notification", args=[message.pk])
    assert client.get(reverse("backoffice:notifications")).status_code == 302
    assert client.post(retry_url, {"attempts": "1"}).status_code == 302
    signed_in(client)
    response = client.get(reverse("backoffice:notifications"))
    assert retry_url.encode() in response.content
    with patch("guestbook.notification_delivery.dispatch_message") as dispatch:
        assert client.post(retry_url, {"attempts": "1"}).status_code == 302
        assert client.post(retry_url, {"attempts": "1"}).status_code == 409
    dispatch.assert_called_once_with(message.pk)
    assert CaseEvent.objects.get(action="notification-retry").actor == "custodian"
