"""Exercise the browser boundary against the real authentication operations."""

import re
from collections.abc import Iterator
from unittest.mock import patch

import pytest
from django.core import mail
from django.test import Client, override_settings

from accounts.models import SignInToken
from core.models import Account

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def web_settings() -> Iterator[None]:
    with override_settings(
        ROOT_URLCONF="accounts.tests.urls",
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        SESSION_COOKIE_SECURE=False,
        CSRF_COOKIE_SECURE=False,
    ):
        yield


def test_link_requires_explicit_post_and_cannot_be_replayed() -> None:
    client = Client(enforce_csrf_checks=True)
    response = client.get("/en/sign-in/")
    assert response.status_code == 200
    response = client.post(
        "/en/sign-in/",
        {
            "email": "person@example.com",
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        },
    )
    assert response.status_code == 200
    assert Account.objects.count() == 0
    assert len(mail.outbox) == 1
    match = re.search(
        r"https://theaiguestbook.org(/en/sign-in/confirm/[^\s]+)",
        str(mail.outbox[0].body),
    )
    assert match is not None
    path = match.group(1)
    response = client.get(path)
    assert response.status_code == 200
    assert response["Referrer-Policy"] == "no-referrer"
    assert "no-store" in response["Cache-Control"]
    assert Account.objects.count() == 0
    assert client.post(path).status_code == 403
    response = client.post(
        path, {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
    )
    assert response.status_code == 302
    assert Account.objects.get().email == "person@example.com"
    assert client.session["account_id"] == Account.objects.get().pk
    assert (
        client.post(
            path, {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        ).status_code
        == 404
    )
    assert client.get("/en/account/").status_code == 200
    assert (
        client.post(
            "/en/sign-out/", {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        ).status_code
        == 302
    )
    assert client.get("/en/account/").status_code == 302


def test_mail_failure_does_not_claim_success_or_sign_in() -> None:
    client = Client()
    with patch("accounts.views.send_mail", side_effect=OSError("unavailable")):
        response = client.post("/fr/sign-in/", {"email": "person@example.com"})
    assert response.status_code == 503
    assert b"temporairement indisponible" in response.content
    assert Account.objects.count() == 0
    assert SignInToken.objects.count() == 1


def test_rate_limit_does_not_issue_another_token() -> None:
    client = Client()
    for _ in range(3):
        assert (
            client.post("/en/sign-in/", {"email": "person@example.com"}).status_code
            == 200
        )
    assert (
        client.post("/en/sign-in/", {"email": "person@example.com"}).status_code == 429
    )
    assert SignInToken.objects.count() == 3
    assert len(mail.outbox) == 3


def test_submission_requires_sign_in() -> None:
    response = Client().get("/en/account/submit/")
    assert response.status_code == 302
    assert Account.objects.count() == 0


def test_self_submission_creates_private_revision_and_consent() -> None:
    account = Account.objects.create(email="person@example.com", locale="en")
    client = Client()
    session = client.session
    session["account_id"] = account.pk
    session.save()
    response = client.post(
        "/en/account/submit/",
        {
            "body": "A personal account.",
            "language": "en",
            "age_band": "16-or-over",
            "identity_mode": "anonymous",
        },
    )
    assert response.status_code == 200
    testimony = account.testimony
    assert testimony.state == "submitted"
    assert testimony.public_id is None
    revision = testimony.revisions.get()
    assert revision.body == "A personal account."
    assert revision.consent.publication_consent_at is not None


def test_parent_preview_does_not_consume_and_confirmation_is_unavailable() -> None:
    from hashlib import sha256

    from core.operations import Submission, submit_testimony

    account = Account.objects.create(email="child@example.com", locale="en")
    token = "parent-proof"
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="A private testimony.",
            language="en",
            age_band="under-16",
            locale="en",
            parent_email="parent@example.com",
            parent_token_hash=sha256(token.encode()).hexdigest(),
        ),
    )
    client = Client()
    response = client.get(f"/en/parent/confirm/{token}/")
    assert response.status_code == 200
    assert b"A private testimony." in response.content
    assert response["Referrer-Policy"] == "no-referrer"
    assert client.post(f"/en/parent/confirm/{token}/").status_code == 503
    assert testimony.revisions.get().consent.parental_consent_at is None
    assert client.get("/en/parent/confirm/incorrect/").status_code == 404


def test_edit_replaces_private_candidate_without_retaining_its_body() -> None:
    from core.operations import Submission, submit_testimony

    account = Account.objects.create(email="person@example.com", locale="en")
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="Old private text.",
            language="en",
            age_band="16-or-over",
            locale="en",
        ),
    )
    client = Client()
    session = client.session
    session["account_id"] = account.pk
    session.save()
    assert client.get("/en/account/edit/").status_code == 200
    response = client.post(
        "/en/account/edit/",
        {
            "body": "Updated private text.",
            "language": "en",
            "age_band": "16-or-over",
            "identity_mode": "anonymous",
        },
    )
    assert response.status_code == 200
    old, new = testimony.revisions.order_by("sequence")
    assert old.body is None
    assert new.body == "Updated private text."
    assert testimony.public_id is None


def test_parent_resend_rotates_before_delivery_and_reports_failure() -> None:
    from hashlib import sha256

    from core.models import ParentalRequest
    from core.operations import Submission, submit_testimony

    account = Account.objects.create(email="child@example.com", locale="fr")
    submit_testimony(
        account.pk,
        Submission(
            body="Texte.",
            language="fr",
            age_band="under-16",
            locale="fr",
            parent_email="parent@example.com",
            parent_token_hash=sha256(b"old-token").hexdigest(),
        ),
    )
    client = Client()
    session = client.session
    session["account_id"] = account.pk
    session.save()
    with (
        patch("accounts.parent_views.PARENT_FLOW_READY", True),
        patch("django.core.mail.send_mail", side_effect=OSError("unavailable")),
    ):
        response = client.post("/fr/account/parent/resend/")
    assert response.status_code == 503
    assert "L'ancien lien ne fonctionne plus" in response.content.decode()
    assert ParentalRequest.objects.get().token_hash != sha256(b"old-token").hexdigest()


def test_parent_withdrawal_receipt_get_is_inert_and_post_is_closed() -> None:
    from hashlib import sha256

    from core.models import ConsentRecord
    from core.operations import Submission, submit_testimony

    account = Account.objects.create(email="child@example.com")
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="Text.",
            language="en",
            age_band="under-16",
            locale="en",
            parent_email="parent@example.com",
            parent_token_hash=sha256(b"request").hexdigest(),
        ),
    )
    consent = ConsentRecord.objects.get(testimony=testimony)
    from django.utils import timezone

    consent.parental_consent_at = timezone.now()
    consent.parental_method = "email-link"
    consent.parent_withdrawal_token_hash = sha256(b"receipt").hexdigest()
    consent.save(
        update_fields=[
            "parental_consent_at",
            "parental_method",
            "parent_withdrawal_token_hash",
        ]
    )
    client = Client()
    response = client.get("/en/parent/withdraw/receipt/")
    assert response.status_code == 200
    assert response["Referrer-Policy"] == "no-referrer"
    assert client.post("/en/parent/withdraw/receipt/").status_code == 503
    consent.refresh_from_db()
    assert consent.parent_withdrawal_token_hash == sha256(b"receipt").hexdigest()
    assert client.get("/en/parent/withdraw/wrong/").status_code == 404


def test_account_closure_request_preview_and_disabled_post_have_no_effect() -> None:
    from privacy_service.models import WithdrawalRequest

    account = Account.objects.create(email="owner@example.com")
    client = Client()
    session = client.session
    session["account_id"] = account.pk
    session.save()
    assert client.get("/en/account/privacy/close/").status_code == 200
    assert client.post("/en/account/privacy/close/").status_code == 503
    assert WithdrawalRequest.objects.count() == 0
    assert Account.objects.filter(pk=account.pk).exists()


def test_privacy_proof_preview_is_inert_and_confirmation_is_unavailable() -> None:
    from django.utils import timezone

    from privacy_service.models import WithdrawalConfirmation, WithdrawalRequest
    from privacy_service.operations import request_account_closure

    account = Account.objects.create(email="owner@example.com")
    target, token = request_account_closure(account.pk, timezone.now())
    client = Client()
    response = client.get(f"/en/privacy/confirm/{token}/")
    assert response.status_code == 200
    assert b"closes your account" in response.content
    assert response["Referrer-Policy"] == "no-referrer"
    assert client.post(f"/en/privacy/confirm/{token}/").status_code == 503
    assert (
        WithdrawalConfirmation.objects.get(request_id=target.request_id).consumed_at
        is None
    )
    assert WithdrawalRequest.objects.get(pk=target.request_id).verified_at is None
    assert client.get("/en/privacy/confirm/wrong/").status_code == 404


def test_url_locale_controls_validation_without_changing_account_preference() -> None:
    account = Account.objects.create(email="owner@example.com", locale="en")
    client = Client()
    session = client.session
    session["account_id"] = account.pk
    session.save()
    french = client.post(
        "/fr/sign-in/", {"email": "not-an-email"}, HTTP_ACCEPT_LANGUAGE="en"
    )
    english = client.post(
        "/en/sign-in/", {"email": "not-an-email"}, HTTP_ACCEPT_LANGUAGE="fr"
    )
    assert french.status_code == english.status_code == 200
    assert "Saisissez une adresse" in french.content.decode()
    assert "Enter a valid email address" in english.content.decode()
    account.refresh_from_db()
    assert account.locale == "en"


def test_explicit_language_switch_updates_preference_only_on_csrf_post() -> None:
    account = Account.objects.create(email="owner@example.com", locale="en")
    client = Client(enforce_csrf_checks=True)
    session = client.session
    session["account_id"] = account.pk
    session.save()
    assert client.get("/fr/account/").status_code == 200
    account.refresh_from_db()
    assert account.locale == "en"
    assert client.post("/fr/language/", {"language": "fr"}).status_code == 403
    response = client.post(
        "/fr/language/",
        {
            "language": "fr",
            "destination": "account",
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        },
    )
    assert response.status_code == 302 and response["Location"] == "/fr/account/"
    account.refresh_from_db()
    assert account.locale == "fr"


def test_signin_email_link_uses_saved_locale_not_request_locale() -> None:
    Account.objects.create(email="owner@example.com", locale="fr")
    response = Client().post("/en/sign-in/", {"email": "owner@example.com"})
    assert response.status_code == 200
    assert "/fr/sign-in/confirm/" in str(mail.outbox[0].body)
