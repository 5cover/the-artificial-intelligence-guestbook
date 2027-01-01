from django.http import HttpRequest, HttpResponse
from django.middleware.csrf import rotate_token
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from backoffice.authentication import moderator_for_session, sign_in
from core.models import Revision


@never_cache
@require_http_methods(["GET", "POST"])
def login(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        if sign_in(
            request.session, request.POST.get("name", ""), request.POST.get("code", "")
        ):
            rotate_token(request)
            return redirect("backoffice:queue")
        return render(request, "backoffice/login.html", {"failed": True}, status=403)
    return render(request, "backoffice/login.html")


@never_cache
@require_POST
def logout(request: HttpRequest) -> HttpResponse:
    request.session.flush()
    return redirect("backoffice:login")


@never_cache
@require_http_methods(["GET"])
def queue(request: HttpRequest) -> HttpResponse:
    moderator = moderator_for_session(request.session)
    if moderator is None:
        return redirect("backoffice:login")
    from django.db.models import Exists, OuterRef, Subquery

    from privacy_service.models import WithdrawalRequest

    latest = (
        Revision.objects.filter(testimony_id=OuterRef("testimony_id"))
        .order_by("-sequence")
        .values("pk")[:1]
    )
    blocked = WithdrawalRequest.objects.filter(
        testimony_id=OuterRef("testimony_id"), blocked=True
    )
    candidates = (
        Revision.objects.filter(
            state="pending",
            testimony__active_legal_hold__isnull=True,
            pk__in=Subquery(latest),
        )
        .annotate(withdrawal_blocked=Exists(blocked))
        .filter(withdrawal_blocked=False)
        .exclude(testimony__moderationrecord__state="scheduled")
        .select_related("testimony")
        .order_by("submitted_at", "pk")
    )
    from django.db.models import Case, IntegerField, Min, Value, When

    from core.models import ModerationRecord, OperatorCase

    report_cases = (
        OperatorCase.objects.filter(kind="report", state__in=["open", "waiting"])
        .annotate(
            priority_rank=Min(
                Case(
                    When(notices__priority="urgent", then=Value(0)),
                    When(notices__priority="high", then=Value(1)),
                    When(notices__priority="normal", then=Value(2)),
                    When(notices__priority="low", then=Value(3)),
                    default=Value(4),
                    output_field=IntegerField(),
                )
            )
        )
        .order_by("priority_rank", "deadline_at", "opened_at", "pk")
    )
    decisions = ModerationRecord.objects.filter(state="scheduled").order_by(
        "effect_due_at"
    )
    return render(
        request,
        "backoffice/queue.html",
        {
            "candidates": candidates,
            "decisions": decisions,
            "report_cases": report_cases,
        },
    )


@never_cache
@require_http_methods(["GET", "POST"])
def candidate(request: HttpRequest, revision_id: int) -> HttpResponse:
    from difflib import unified_diff

    from django.db.models import OuterRef, Subquery
    from django.shortcuts import get_object_or_404

    from backoffice.forms import CandidateDecisionForm
    from backoffice.workbench import Intent, stage
    from privacy_service.models import WithdrawalRequest

    if moderator_for_session(request.session) is None:
        return redirect("backoffice:login")
    latest = (
        Revision.objects.filter(testimony_id=OuterRef("testimony_id"))
        .order_by("-sequence")
        .values("pk")[:1]
    )
    revision = get_object_or_404(
        Revision.objects.select_related("testimony", "testimony__archived_revision"),
        pk=revision_id,
        pk__in=Subquery(latest),
        state="pending",
        testimony__active_legal_hold__isnull=True,
    )
    if WithdrawalRequest.objects.filter(
        testimony=revision.testimony, blocked=True
    ).exists():
        from django.http import Http404

        raise Http404
    if request.method == "POST":
        form = CandidateDecisionForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data["action"]
            assert action in {"return", "refuse"}
            stage(
                request.session,
                Intent(
                    action=action,
                    testimony_id=revision.testimony_id,
                    revision_id=revision.pk,
                    decision_id=None,
                    reason=form.cleaned_data["reason"],
                    note=form.cleaned_data["note"] or None,
                ),
            )
            return redirect("backoffice:tray")
    else:
        form = CandidateDecisionForm()
    baseline = (
        revision.testimony.archived_revision
        if revision.testimony.state == "published"
        else None
    )
    diff = (
        ""
        if baseline is None
        else "\n".join(
            unified_diff(
                (baseline.body or "").splitlines(),
                (revision.body or "").splitlines(),
                fromfile="Approved baseline",
                tofile="Candidate",
                lineterm="",
            )
        )
    )
    fields = [
        (field.verbose_name, getattr(revision, field.name))
        for field in revision._meta.fields
        if field.name not in {"id", "testimony", "body", "review_record", "search_text"}
    ]
    return render(
        request,
        "backoffice/candidate.html",
        {
            "revision": revision,
            "baseline": baseline,
            "diff": diff,
            "fields": fields,
            "form": form,
        },
    )


@never_cache
@require_http_methods(["GET", "POST"])
def scheduled(request: HttpRequest, decision_id: int) -> HttpResponse:
    from django.shortcuts import get_object_or_404

    from backoffice.forms import ScheduledDecisionForm
    from backoffice.workbench import Intent, stage
    from core.models import ModerationRecord

    if moderator_for_session(request.session) is None:
        return redirect("backoffice:login")
    decision = get_object_or_404(
        ModerationRecord, pk=decision_id, state="scheduled", testimony__isnull=False
    )
    if request.method == "POST":
        form = ScheduledDecisionForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data["action"]
            assert action in {"appeal", "cancel"}
            received = form.cleaned_data["received_at"]
            assert decision.testimony_id is not None
            stage(
                request.session,
                Intent(
                    action=action,
                    testimony_id=decision.testimony_id,
                    revision_id=decision.revision_id,
                    decision_id=decision.pk,
                    reason=form.cleaned_data["reason"],
                    received_at=received.isoformat() if received else None,
                ),
            )
            return redirect("backoffice:tray")
    else:
        form = ScheduledDecisionForm()
    return render(
        request, "backoffice/scheduled.html", {"decision": decision, "form": form}
    )


@never_cache
@require_http_methods(["GET", "POST"])
def tray(request: HttpRequest) -> HttpResponse:
    from backoffice.workbench import apply, discard, intentions
    from core.operations import OperationRefused

    moderator = moderator_for_session(request.session)
    if moderator is None:
        return redirect("backoffice:login")
    result = None
    if request.method == "POST":
        try:
            index = int(request.POST.get("index", ""))
            actions = intentions(request.session)
            if index < 0 or index >= len(actions):
                raise ValueError
        except ValueError:
            return HttpResponse("Invalid staged action", status=400)
        if request.POST.get("operation") == "discard":
            discard(request.session, index)
            result = "Staged action discarded; no decision was applied."
        elif request.POST.get("operation") == "apply":
            try:
                from guestbook.notification_delivery import dispatch_message

                result = apply(
                    actions[index], moderator.name, dispatch=dispatch_message
                )
            except OperationRefused as exc:
                result = f"Not applied: {exc}. Review or discard this staged action."
            else:
                discard(request.session, index)
        else:
            return HttpResponse("Invalid operation", status=400)
    return render(
        request,
        "backoffice/tray.html",
        {"actions": enumerate(intentions(request.session)), "result": result},
    )


@never_cache
@require_http_methods(["GET", "POST"])
def report_case(request: HttpRequest, case_id: int) -> HttpResponse:
    """Show report metadata first; disclosure of reported grounds requires a POST."""
    from django.shortcuts import get_object_or_404

    from core.models import OperatorCase
    from notifications.models import OutcomeMessage

    if moderator_for_session(request.session) is None:
        return redirect("backoffice:login")
    case = get_object_or_404(OperatorCase, pk=case_id, kind="report")
    notices = list(case.notices.order_by("received_at", "pk"))
    notice_ids = [notice.pk for notice in notices]
    effects = OutcomeMessage.objects.filter(notice_id__in=notice_ids).order_by(
        "created_at"
    )
    show_details = (
        request.method == "POST" and request.POST.get("action") == "show-grounds"
    )
    return render(
        request,
        "backoffice/report_case.html",
        {
            "case": case,
            "notices": notices,
            "effects": effects,
            "show_details": show_details,
        },
    )
