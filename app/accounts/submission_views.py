"""Authenticated contribution boundary, gated on the reviewed legal texts."""

from typing import Literal, cast

from django.conf import settings
from django.db import transaction
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from accounts.submission_form import SubmissionForm, localize_french
from accounts.views import _locale, _private
from core.domain import OperationRefused
from core.models import Account, Testimony
from core.operations import Submission, submit_testimony

LEGAL_COPY_COMPLETE = False


@never_cache
@require_http_methods(["GET", "POST"])
def submit(request: HttpRequest, locale: str) -> HttpResponse:
    """Accept only an authenticated first submission with displayed consent text.

    Disabled until the operator explicitly confirms the actual legal text is
    reviewed. The domain operation serializes the one-testimony invariant.
    Parental submissions remain unavailable until their mail and confirmation
    boundary is connected; never record a parental request that cannot be used.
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
    account_id = request.session.get("account_id")
    account = (
        Account.objects.filter(pk=account_id).first()
        if isinstance(account_id, int)
        else None
    )
    if account is None:
        return _private(redirect("accounts:sign_in", locale=locale))
    if account.restricted or Testimony.objects.filter(account=account).exists():
        raise Http404
    form = SubmissionForm(request.POST if request.method == "POST" else None)
    if locale == "fr":
        localize_french(form)
    status = 200
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["age_band"] == "under-16":
            return _private(
                render(
                    request,
                    "accounts/submission_unavailable.html",
                    {"locale": locale},
                    status=503,
                )
            )
        submission = form.to_submission(
            locale=cast(Literal["en", "fr"], locale),
            licence_version="draft-2026-12-30",
            terms_version="draft-2026-12-30",
            privacy_version="draft-2026-12-30",
            parent_token_hash=None,
        )
        try:
            submit_testimony(account.pk, submission)
        except OperationRefused:
            form.add_error(
                None,
                "Veuillez vérifier les champs du témoignage et de l'identité."
                if locale == "fr"
                else "Please check the testimony and identity fields.",
            )
            status = 400
        else:
            response = render(
                request, "accounts/submission_received.html", {"locale": locale}
            )
            return _private(response)
    return _private(
        render(
            request,
            "accounts/submission.html",
            {"locale": locale, "form": form},
            status=status,
        )
    )


def _hide_unavailable(testimony_id: int, revision_id: int) -> None:
    """Never claim that a hide was durably recorded while the journal is absent."""
    raise OSError("independent hide journal unavailable")


@transaction.atomic
def _submit_private_edit(
    account_id: int, submission: Submission, hide_until_approved: bool
) -> None:
    """Lock in domain order and refuse if concurrent moderation published first."""
    from core.operations import submit_edit
    from privacy_service.models import EditionGate

    EditionGate.objects.select_for_update().get(pk=1)
    account = Account.objects.select_for_update().get(pk=account_id)
    testimony = Testimony.objects.select_for_update().get(account=account)
    if testimony.state != "submitted" or testimony.archived_revision_id is not None:
        raise OperationRefused("published edit is unavailable")
    submit_edit(
        account_id,
        submission,
        _hide_unavailable,
        hide_until_approved=hide_until_approved,
    )


@never_cache
@require_http_methods(["GET", "POST"])
def edit(request: HttpRequest, locale: str) -> HttpResponse:
    """Accept edits of never-published testimonies without bypassing the journal.

    Edits of a published baseline and parental-path edits stay unavailable until
    their durable hide and parent-delivery dependencies exist. Domain operations
    recheck ownership, candidate state and restrictions inside their transaction.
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
    account_id = request.session.get("account_id")
    account = (
        Account.objects.filter(pk=account_id).first()
        if isinstance(account_id, int)
        else None
    )
    if account is None:
        return _private(redirect("accounts:sign_in", locale=locale))
    testimony = Testimony.objects.filter(
        account=account,
        state="submitted",
        active_legal_hold__isnull=True,
        archived_revision__isnull=True,
    ).first()
    if account.restricted or testimony is None:
        raise Http404
    revision = testimony.revisions.order_by("-sequence").first()
    if revision is None or revision.body is None:
        raise Http404
    fields = [name for name in SubmissionForm.base_fields if hasattr(revision, name)]
    initial = {name: getattr(revision, name) for name in fields}
    initial["authorship_partial"] = {True: "yes", False: "no", None: ""}[
        revision.authorship_partial
    ]
    initial["tools_used"] = "\n".join(revision.tools_used or [])
    initial["age_band"] = ""
    initial["summary"] = ""
    form = SubmissionForm(
        request.POST if request.method == "POST" else None, initial=initial
    )
    if locale == "fr":
        localize_french(form)
    status = 200
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["age_band"] == "under-16":
            return _private(
                render(
                    request,
                    "accounts/submission_unavailable.html",
                    {"locale": locale},
                    status=503,
                )
            )
        submission = form.to_submission(
            locale=cast(Literal["en", "fr"], locale),
            licence_version="draft-2026-12-30",
            terms_version="draft-2026-12-30",
            privacy_version="draft-2026-12-30",
            parent_token_hash=None,
        )
        try:
            _submit_private_edit(
                account.pk, submission, form.cleaned_data["hide_until_approved"]
            )
        except OperationRefused:
            form.add_error(
                None,
                "Veuillez vérifier les champs du témoignage et de l'identité."
                if locale == "fr"
                else "Please check the testimony and identity fields.",
            )
            status = 400
        except OSError:
            return _private(
                render(
                    request,
                    "accounts/submission_unavailable.html",
                    {"locale": locale},
                    status=503,
                )
            )
        else:
            return _private(
                render(request, "accounts/submission_received.html", {"locale": locale})
            )
    return _private(
        render(
            request,
            "accounts/submission.html",
            {"locale": locale, "form": form},
            status=status,
        )
    )
