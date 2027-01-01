from django.conf import settings
from django.core.mail import send_mail
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from accounts.rate_limits import RateLimitExceeded
from guestbook.notification_delivery import dispatch_message
from reports.forms import ReportForm
from reports.operations import ReportRefused, confirm_report, submit_report


def _locale(request: HttpRequest) -> str:
    value = getattr(request, "LANGUAGE_CODE", "en").split("-", 1)[0]
    return value if value in {"en", "fr"} else "en"


@never_cache
@require_http_methods(["GET", "POST"])
def report(request: HttpRequest, public_id: str) -> HttpResponse:
    locale = _locale(request)
    if request.method == "POST":
        form = ReportForm(request.POST)
        if form.is_valid():
            from django.utils import timezone

            email = form.cleaned_data["email"] or None
            try:
                token = submit_report(
                    public_id,
                    form.cleaned_data["reason"],
                    form.cleaned_data["grounds"],
                    locale,
                    email,
                    request.META["REMOTE_ADDR"],
                    timezone.now(),
                    dispatch=dispatch_message,
                )
            except RateLimitExceeded:
                return render(
                    request,
                    "reports/result.html",
                    {"locale": locale, "status": "limited"},
                    status=429,
                )
            except ReportRefused:
                raise Http404 from None
            if token is not None:
                assert email is not None
                url = settings.PUBLIC_BASE_URL.rstrip("/") + reverse(
                    "reports:confirm", args=[token]
                )
                subject = (
                    "Confirm your report"
                    if locale == "en"
                    else "Confirmez votre signalement"
                )
                body = (
                    "Confirm your report using this link: "
                    if locale == "en"
                    else "Confirmez votre signalement avec ce lien : "
                ) + url
                try:
                    sent = send_mail(
                        subject, body, settings.DEFAULT_FROM_EMAIL, [email]
                    )
                except Exception:
                    sent = 0
                if sent != 1:
                    return render(
                        request,
                        "reports/result.html",
                        {"locale": locale, "status": "delivery-failed"},
                        status=503,
                    )
                status = "confirmation-sent"
            else:
                status = "received"
            return render(
                request, "reports/result.html", {"locale": locale, "status": status}
            )
    else:
        form = ReportForm()
    return render(
        request,
        "reports/report.html",
        {"form": form, "public_id": public_id, "locale": locale},
    )


@never_cache
@require_http_methods(["GET", "POST"])
def confirm(request: HttpRequest, token: str) -> HttpResponse:
    locale = _locale(request)
    if request.method == "POST":
        from django.utils import timezone

        try:
            confirm_report(token, timezone.now(), dispatch=dispatch_message)
        except RateLimitExceeded:
            return render(
                request,
                "reports/result.html",
                {"locale": locale, "status": "limited"},
                status=429,
            )
        except ReportRefused:
            return render(
                request,
                "reports/result.html",
                {"locale": locale, "status": "invalid"},
                status=400,
            )
        return render(
            request, "reports/result.html", {"locale": locale, "status": "received"}
        )
    return render(request, "reports/confirm.html", {"locale": locale})
