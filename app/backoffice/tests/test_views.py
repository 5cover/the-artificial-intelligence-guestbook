import pyotp
import pytest
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from backoffice.models import ModeratorCredential
from core.models import Account, ModerationRecord, Revision, Testimony

pytestmark = pytest.mark.django_db(transaction=True)


@override_settings(
    ROOT_URLCONF="backoffice.private_urls", SESSION_ENGINE="backoffice.session_backend"
)
def test_private_queue_requires_moderator_and_excludes_held_content(
    client: Client,
) -> None:
    moderator = ModeratorCredential.objects.create(
        name="custodian", totp_secret=pyotp.random_base32()
    )
    held_account = Account.objects.create(email="held@example.org")
    held = Testimony.objects.create(account=held_account)
    hold = ModerationRecord.objects.create(
        testimony=held,
        decision="quarantine",
        actor="custodian",
        decided_at=timezone.now(),
    )
    held.active_legal_hold = hold
    held.save(update_fields=["active_legal_hold"])
    Revision.objects.create(
        testimony=held, sequence=1, body="held text", submitted_at=timezone.now()
    )
    response = client.get(reverse("backoffice:queue"))
    assert response.status_code == 302
    response = client.post(
        reverse("backoffice:login"),
        {"name": moderator.name, "code": pyotp.TOTP(moderator.totp_secret).now()},
    )
    assert response.status_code == 302
    response = client.get(reverse("backoffice:queue"))
    assert response.status_code == 200
    assert b"held text" not in response.content
    assert f"Testimony {held.pk},".encode() not in response.content
    moderator.active = False
    moderator.save(update_fields=["active"])
    assert client.get(reverse("backoffice:queue")).status_code == 302


@override_settings(
    ROOT_URLCONF="backoffice.private_urls", SESSION_ENGINE="backoffice.session_backend"
)
def test_sign_in_requires_csrf() -> None:
    client = Client(enforce_csrf_checks=True)
    response = client.post(
        reverse("backoffice:login"), {"name": "custodian", "code": "000000"}
    )
    assert response.status_code == 403


@override_settings(
    ROOT_URLCONF="backoffice.private_urls", SESSION_ENGINE="backoffice.session_backend"
)
def test_private_sessions_are_not_stored_in_public_session_table(
    client: Client,
) -> None:
    from django.contrib.sessions.models import Session

    from backoffice.models import ModeratorSession

    moderator = ModeratorCredential.objects.create(
        name="custodian", totp_secret=pyotp.random_base32()
    )
    response = client.post(
        reverse("backoffice:login"),
        {"name": moderator.name, "code": pyotp.TOTP(moderator.totp_secret).now()},
    )
    assert response.status_code == 302
    key = client.cookies["sessionid"].value
    assert ModeratorSession.objects.filter(session_key=key).exists()
    assert not Session.objects.filter(session_key=key).exists()
