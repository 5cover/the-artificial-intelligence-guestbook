"""Private parental preview; confirmation stays closed until recovery is wired."""

from hashlib import sha256

from django.conf import settings
from django.db.models import OuterRef, Subquery
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from accounts.submission_form import SubmissionForm, localize_french
from accounts.submission_views import LEGAL_COPY_COMPLETE
from accounts.views import _locale, _private
from core.models import ParentalRequest, Revision
from privacy_service.models import WithdrawalRequest


def _current_request(token: str) -> ParentalRequest:
    """Find only a live link for the current unheld candidate, without consuming it."""
    latest = (
        Revision.objects.filter(testimony_id=OuterRef("revision__testimony_id"))
        .order_by("-sequence")
        .values("pk")[:1]
    )
    blocked = WithdrawalRequest.objects.filter(blocked=True).values("testimony_id")
    parent_request = (
        ParentalRequest.objects.select_related(
            "revision", "revision__testimony", "revision__testimony__account"
        )
        .filter(
            token_hash=sha256(token.encode("utf-8")).hexdigest(),
            expires_at__gt=timezone.now(),
            revision_id=Subquery(latest),
            revision__state__in=["pending", "approved"],
            revision__testimony__active_legal_hold__isnull=True,
            revision__testimony__state__in=["submitted", "published", "awaiting-edit"],
        )
        .exclude(revision__testimony_id__in=blocked)
        .first()
    )
    if parent_request is None or parent_request.revision.testimony.account is None:
        raise Http404
    if (
        parent_request.parent_email.strip().casefold()
        == parent_request.revision.testimony.account.email.strip().casefold()
    ):
        raise Http404
    return parent_request


@never_cache
@require_http_methods(["GET", "POST"])
def parental_confirmation(
    request: HttpRequest, locale: str, token: str
) -> HttpResponse:
    """Preview the exact candidate without consuming proof; POST cannot yet confirm.

    POST must remain closed until independently durable publication reservations
    and a working parental withdrawal receipt are both available. Approval can
    race with confirmation, so even a currently pending candidate needs that path.
    """
    _locale(locale)
    if not LEGAL_COPY_COMPLETE or not getattr(
        settings, "GUESTBOOK_LEGAL_TEXTS_READY", False
    ):
        return _private(
            render(
                request,
                "accounts/submission_unavailable.html",
                {"locale": locale},
                status=503,
            )
        )
    parent_request = _current_request(token)
    if request.method == "POST":
        return _private(
            render(
                request,
                "accounts/submission_unavailable.html",
                {"locale": locale},
                status=503,
            )
        )
    revision = parent_request.revision
    form = SubmissionForm()
    if locale == "fr":
        localize_french(form)
    details = []
    for name, field in form.fields.items():
        if name in {
            "body",
            "age_band",
            "parent_email",
            "hide_until_approved",
        } or not hasattr(revision, name):
            continue
        value = getattr(revision, name)
        if value is None or value == []:
            continue
        if name == "authorship_partial":
            value = (
                ("Oui" if value else "Non")
                if locale == "fr"
                else ("Yes" if value else "No")
            )
        elif isinstance(value, list):
            value = ", ".join(str(item) for item in value)
        details.append((field.label or name.replace("_", " ").capitalize(), value))
    return _private(
        render(
            request,
            "accounts/parent_confirmation.html",
            {"locale": locale, "revision": revision, "details": details},
        )
    )


PARENT_FLOW_READY = False


@never_cache
@require_http_methods(["POST"])
def resend_parental_link(request: HttpRequest, locale: str) -> HttpResponse:
    """Rotate the current proof and attempt delivery only when confirmation works.

    Rotation commits before mail. Delivery failure invalidates the previous link;
    it does not pretend that the new one was delivered or restore the old proof.
    """
    from smtplib import SMTPException

    from django.core.mail import send_mail
    from django.shortcuts import redirect
    from django.template.loader import render_to_string
    from django.urls import reverse

    from accounts.rate_limits import RateLimitExceeded
    from core.domain import OperationRefused
    from core.models import Account, Testimony
    from core.operations import resend_parental_request

    _locale(locale)
    if (
        not PARENT_FLOW_READY
        or not LEGAL_COPY_COMPLETE
        or not getattr(settings, "GUESTBOOK_LEGAL_TEXTS_READY", False)
    ):
        return _private(
            render(
                request,
                "accounts/submission_unavailable.html",
                {"locale": locale},
                status=503,
            )
        )
    account_id = request.session.get("account_id")
    account = (
        Account.objects.filter(pk=account_id).first()
        if isinstance(account_id, int)
        else None
    )
    if account is None:
        return _private(redirect("accounts:sign_in", locale=locale))
    testimony = Testimony.objects.filter(account=account).first()
    revision = testimony.revisions.order_by("-sequence").first() if testimony else None
    if revision is None:
        raise Http404
    try:
        address, token = resend_parental_request(
            account.pk, revision.pk, timezone.now()
        )
    except RateLimitExceeded:
        return _private(
            render(
                request,
                "accounts/parent_delivery.html",
                {"locale": locale, "status": "limited"},
                status=429,
            )
        )
    except OperationRefused as exc:
        raise Http404 from exc
    mail_locale = account.locale if account.locale in {"en", "fr"} else "en"
    link = settings.PUBLIC_BASE_URL.rstrip("/") + reverse(
        "accounts:parental_confirmation", kwargs={"locale": mail_locale, "token": token}
    )
    subject = render_to_string(
        f"accounts/mail/parent_request/{mail_locale}_subject.txt"
    ).strip()
    body = render_to_string(
        f"accounts/mail/parent_request/{mail_locale}_body.txt", {"link": link}
    )
    try:
        sent = send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [address])
    except (OSError, SMTPException):
        sent = 0
    return _private(
        render(
            request,
            "accounts/parent_delivery.html",
            {"locale": locale, "status": "sent" if sent else "failed"},
            status=200 if sent else 503,
        )
    )


@never_cache
@require_http_methods(["GET", "POST"])
def parental_withdrawal(request: HttpRequest, locale: str, token: str) -> HttpResponse:
    """Show a receipt holder's available action; never mutate on GET.

    POST remains unavailable until independently recoverable restriction writes
    and edition correction are connected. This privacy endpoint is not gated on
    whether new submissions are open.
    """
    from core.models import ConsentRecord

    _locale(locale)
    consent = (
        ConsentRecord.objects.select_related(
            "testimony", "testimony__archived_revision"
        )
        .filter(
            parent_withdrawal_token_hash=sha256(token.encode("utf-8")).hexdigest(),
            parental_consent_at__isnull=False,
        )
        .first()
    )
    if consent is None or consent.testimony.state == "withdrawn":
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
    baseline = consent.testimony.archived_revision
    editions_only = (
        baseline is not None
        and ConsentRecord.objects.filter(
            revision=baseline, declared_age_band="16-or-over"
        ).exists()
    )
    return _private(
        render(
            request,
            "accounts/parent_withdrawal.html",
            {"locale": locale, "editions_only": editions_only},
        )
    )
