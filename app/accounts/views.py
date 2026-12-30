"""Contributor sign-in: proof of mailbox control precedes session creation."""

import logging
from smtplib import SMTPException

from django import forms
from django.conf import settings
from django.core.mail import send_mail
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from accounts.authentication import redeem_sign_in, request_sign_in
from accounts.rate_limits import RateLimitExceeded
from core.models import Account

logger = logging.getLogger(__name__)


class SignInForm(forms.Form):
    email = forms.EmailField(max_length=254)


def _locale(locale: str) -> str:
    if locale not in {"en", "fr"}:
        raise Http404
    return locale


def _private(response: HttpResponse) -> HttpResponse:
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@never_cache
@require_http_methods(["GET", "POST"])
def sign_in(request: HttpRequest, locale: str) -> HttpResponse:
    """Issue a short-lived proof without disclosing whether an account exists.

    Rate limits and the proof commit together. Delivery follows the commit, so
    delivery failure is reported without creating a session or claiming success.
    """
    _locale(locale)
    form = SignInForm(request.POST if request.method == "POST" else None)
    status = 200
    sent = False
    if request.method == "POST" and form.is_valid():
        try:
            token = request_sign_in(
                form.cleaned_data["email"],
                request.META.get("REMOTE_ADDR", ""),
                timezone.now(),
            )
            existing = (
                Account.objects.filter(email=form.cleaned_data["email"].strip().lower())
                .only("locale")
                .first()
            )
            mail_locale = (
                existing.locale
                if existing and existing.locale in {"en", "fr"}
                else locale
            )
            with translation.override(mail_locale):
                link = settings.PUBLIC_BASE_URL.rstrip("/") + reverse(
                    "accounts:confirm_sign_in", kwargs={"token": token}
                )
            subject = render_to_string(
                f"accounts/mail/sign_in/{mail_locale}_subject.txt"
            ).strip()
            body = render_to_string(
                f"accounts/mail/sign_in/{mail_locale}_body.txt", {"link": link}
            )
            sent = bool(
                send_mail(
                    subject,
                    body,
                    settings.DEFAULT_FROM_EMAIL,
                    [form.cleaned_data["email"]],
                )
            )
            if not sent:
                status = 503
        except RateLimitExceeded:
            status = 429
        except (SMTPException, OSError):
            logger.warning("Sign-in mail delivery failed")
            status = 503
        except ValueError:
            logger.error("Sign-in request has an invalid remote address")
            status = 503
    return _private(
        render(
            request,
            "accounts/sign_in.html",
            {"form": form, "locale": locale, "sent": sent, "status": status},
            status=status,
        )
    )


@never_cache
@require_http_methods(["GET", "POST"])
def confirm_sign_in(request: HttpRequest, locale: str, token: str) -> HttpResponse:
    """GET never consumes the link; a CSRF-protected POST consumes it once."""
    _locale(locale)
    if request.method == "POST":
        account = redeem_sign_in(token, locale, timezone.now())
        if account is None:
            raise Http404
        request.session.flush()
        request.session["account_id"] = account.pk
        return _private(redirect("accounts:account"))
    return _private(
        render(request, "accounts/confirm_sign_in.html", {"locale": locale})
    )


@never_cache
@require_http_methods(["GET"])
def account(request: HttpRequest, locale: str) -> HttpResponse:
    _locale(locale)
    account_id = request.session.get("account_id")
    account = (
        Account.objects.filter(pk=account_id).first()
        if isinstance(account_id, int)
        else None
    )
    if account is None:
        request.session.flush()
        return _private(redirect("accounts:sign_in"))
    from core.models import Testimony

    can_submit = (
        not account.restricted
        and not Testimony.objects.filter(account=account).exists()
    )
    return _private(
        render(
            request,
            "accounts/account.html",
            {"account": account, "locale": locale, "can_submit": can_submit},
        )
    )


@never_cache
@require_POST
def sign_out(request: HttpRequest, locale: str) -> HttpResponse:
    _locale(locale)
    request.session.flush()
    return _private(redirect("accounts:sign_in"))


@never_cache
@require_POST
def choose_language(request: HttpRequest, locale: str) -> HttpResponse:
    """Explicit choice updates a signed-in account; localized links do not."""
    _locale(locale)
    selected = request.POST.get("language")
    if selected not in {"en", "fr"}:
        raise Http404
    account_id = request.session.get("account_id")
    if isinstance(account_id, int):
        Account.objects.filter(pk=account_id).update(locale=selected)
    with translation.override(selected):
        if request.POST.get("destination") == "account" and isinstance(account_id, int):
            return _private(redirect("accounts:account"))
        return _private(redirect(f"/{selected}/"))
