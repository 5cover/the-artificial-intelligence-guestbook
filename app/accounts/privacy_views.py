"""Contributor privacy request pages; destructive confirmation is fail-closed."""

from hashlib import sha256
from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from accounts.views import _locale, _private
from core.models import Account, Testimony
from privacy_service.models import WithdrawalConfirmation
from privacy_service.operations import (
    InvalidConfirmation,
    request_account_closure,
    request_withdrawal,
)

PRIVACY_FLOW_READY = False


def _account(request: HttpRequest) -> Account | None:
    account_id = request.session.get("account_id")
    return (
        Account.objects.filter(pk=account_id).first()
        if isinstance(account_id, int)
        else None
    )


@never_cache
@require_http_methods(["GET", "POST"])
def privacy_request(request: HttpRequest, locale: str, action: str) -> HttpResponse:
    """Issue a scoped fresh proof only after its full verification path is ready.

    GET is a preview and never creates a request. POST commits the unverified
    request before attempting delivery; failed delivery cannot verify or erase.
    """
    _locale(locale)
    if action not in {"withdraw", "close"}:
        raise Http404
    account = _account(request)
    if account is None:
        return _private(redirect("accounts:sign_in"))
    if request.method == "GET":
        return _private(
            render(
                request,
                "accounts/privacy_request.html",
                {"locale": locale, "action": action},
            )
        )
    if not PRIVACY_FLOW_READY:
        return _private(
            render(
                request,
                "accounts/submission_unavailable.html",
                {"locale": locale},
                status=503,
            )
        )
    now = timezone.now()
    try:
        if action == "close":
            _, token = request_account_closure(account.pk, now)
        else:
            testimony = Testimony.objects.filter(account=account).first()
            if testimony is None:
                raise Http404
            _, token = request_withdrawal(account.pk, testimony.pk, "testimony", now)
    except InvalidConfirmation as exc:
        raise Http404 from exc
    mail_locale = account.locale if account.locale in {"en", "fr"} else "en"
    with translation.override(mail_locale):
        link = settings.PUBLIC_BASE_URL.rstrip("/") + reverse(
            "accounts:privacy_confirmation", kwargs={"token": token}
        )
    subject = render_to_string(
        f"accounts/mail/privacy_confirmation/{mail_locale}_subject.txt"
    ).strip()
    body = render_to_string(
        f"accounts/mail/privacy_confirmation/{mail_locale}_body.txt",
        {"link": link, "action": action},
    )
    try:
        sent = send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [account.email])
    except (OSError, SMTPException):
        sent = 0
    return _private(
        render(
            request,
            "accounts/privacy_delivery.html",
            {"locale": locale, "sent": bool(sent)},
            status=200 if sent else 503,
        )
    )


@never_cache
@require_http_methods(["GET", "POST"])
def privacy_confirmation(request: HttpRequest, locale: str, token: str) -> HttpResponse:
    """Preview the proof's exact scope; GET cannot consume or execute a request."""
    _locale(locale)
    proof = (
        WithdrawalConfirmation.objects.select_related("request")
        .filter(
            token_hash=sha256(token.encode("utf-8")).hexdigest(),
            expires_at__gt=timezone.now(),
            consumed_at__isnull=True,
            request__verified_at__isnull=True,
        )
        .first()
    )
    if proof is None or proof.scope not in {"testimony", "account"}:
        raise Http404
    if request.method == "POST":
        return _private(
            render(
                request,
                "accounts/submission_unavailable.html",
                {"locale": locale},
                status=503,
            )
        )
    return _private(
        render(
            request,
            "accounts/privacy_confirmation.html",
            {"locale": locale, "scope": proof.scope},
        )
    )
