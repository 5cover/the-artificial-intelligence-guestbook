"""Public read endpoints use the same eligibility and projection as editions."""

import re
from typing import Any

from django.conf import settings
from django.db import connections, transaction
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.cache import patch_vary_headers
from django.utils.safestring import mark_safe
from django.utils.translation import get_language_from_request
from django.views.decorators.http import require_GET

from accounts.rate_limits import RateLimitExceeded, consume_search_limit
from privacy_service.models import EditionGate

from .discovery import PAGE_SIZE, browse
from .projection import ProjectionRefused, public_record_by_id, public_status
from .records import index_entry
from .rendering import render_markdown, rendered_text

_PUBLIC_ID = re.compile(r"[1-9][0-9]*", re.ASCII)


def _read(public_id: str) -> tuple[str, dict[str, Any] | None]:
    """Return a frozen public record or a content-free status under the gate.

    All operations changing eligibility or the selected payload must hold the same
    gate until commit. A request that begins after a hide commits cannot read the
    old record. Responses already returned cannot be recalled by this mechanism.
    """
    if _PUBLIC_ID.fullmatch(public_id) is None:
        return "missing", None
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        status = public_status(public_id, using=settings.PUBLIC_READ_DATABASE)
        if status != "public":
            return status, None
        try:
            return "public", public_record_by_id(
                public_id, using=settings.PUBLIC_READ_DATABASE
            )
        except ProjectionRefused:
            return "missing", None


def _response(content: str, *, status: int = 200) -> HttpResponse:
    response = HttpResponse(content, status=status)
    response["Cache-Control"] = "no-store"
    return response


def _status_response(status: str, public_id: str, locale: str) -> HttpResponse:
    if status == "withdrawn":
        return _response(
            render_to_string(
                "archive_service/withdrawn.html",
                {"public_id": public_id, "locale": locale},
            ),
            status=410,
        )
    return _response("Not found", status=404)


@require_GET
def home(request: HttpRequest, locale: str | None = None) -> HttpResponse:
    if locale is None:
        language = get_language_from_request(request).split("-", 1)[0]
        language = language if language in {"en", "fr"} else "en"
        response = HttpResponseRedirect(f"/{language}/")
        patch_vary_headers(response, ["Accept-Language"])
        return response
    if locale not in {"en", "fr"}:
        return _response("Not found", status=404)
    return _response(
        render_to_string(
            "archive_service/home.html", {"locale": locale}, request=request
        )
    )


@require_GET
def listing(request: HttpRequest, locale: str) -> HttpResponse:
    """Browse public records without deriving results from private source tables."""
    if locale not in {"en", "fr"}:
        return _response("Not found", status=404)
    query = request.GET.get("q", "").strip()
    language = request.GET.get("language", "").strip()
    relationship = request.GET.get("relationship", "").strip()
    raw_period = request.GET.get("period", "")
    raw_page = request.GET.get("page", "1")
    if (
        len(query) > 200
        or len(language) > 35
        or len(relationship) > 30
        or (raw_period and not re.fullmatch(r"[0-9]{4}", raw_period, re.ASCII))
        or not re.fullmatch(r"[1-9][0-9]{0,5}", raw_page, re.ASCII)
    ):
        return _response("Invalid search", status=400)
    page = int(raw_page)
    if query:
        try:
            with transaction.atomic():
                consume_search_limit(
                    request.META.get("REMOTE_ADDR", ""), timezone.now()
                )
        except RateLimitExceeded:
            return _response("Too many requests", status=429)
        except ValueError:
            return _response("Invalid client address", status=400)
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        results = browse(
            query=query,
            language=language,
            period=int(raw_period) if raw_period else None,
            relationship=relationship,
            page=page,
        )
    if page > 1 and (page - 1) * PAGE_SIZE >= results.total:
        return _response("Not found", status=404)
    for record in results.records:
        text = record["search_text"] or rendered_text(record["body"])
        record["preview"] = text[:300] + ("..." if len(text) > 300 else "")
    parameters = request.GET.copy()
    parameters.pop("page", None)
    parameters["page"] = str(page - 1)
    previous_url = f"?{parameters.urlencode()}" if page > 1 else None
    parameters["page"] = str(page + 1)
    next_url = (
        f"?{parameters.urlencode()}" if page * PAGE_SIZE < results.total else None
    )
    response = _response(
        render_to_string(
            "archive_service/listing.html",
            {
                "locale": locale,
                "results": results,
                "query": query,
                "language": language,
                "period": raw_period,
                "relationship": relationship,
                "previous_url": previous_url,
                "next_url": next_url,
            },
        )
    )
    if query or language or raw_period or relationship:
        response["X-Robots-Tag"] = "noindex"
    return response


@require_GET
def testimony(
    request: HttpRequest, public_id: str, locale: str | None = None
) -> HttpResponse:
    if locale is not None and locale not in {"en", "fr"}:
        return _status_response("missing", public_id, "en")
    status, record = _read(public_id)
    language = locale or get_language_from_request(request).split("-", 1)[0]
    if language not in {"en", "fr"}:
        language = "en"
    if status != "public" or record is None:
        return _status_response(status, public_id, language)
    if locale is None:
        response = HttpResponseRedirect(f"/{language}/testimonies/{public_id}")
        response["Cache-Control"] = "no-store"
        patch_vary_headers(response, ["Accept-Language"])
        return response
    html = render_to_string(
        "archive_service/testimony.html",
        {
            "record": record,
            "locale": locale,
            "body_html": mark_safe(render_markdown(record["body"])),
        },
    )
    return _response(html)


@require_GET
def testimony_data(request: HttpRequest, public_id: str) -> HttpResponse:
    status, record = _read(public_id)
    if status == "withdrawn":
        response = JsonResponse(
            {"public_id": public_id, "status": "withdrawn"}, status=410
        )
    elif status == "public" and record is not None:
        response = JsonResponse(record, json_dumps_params={"ensure_ascii": False})
    else:
        response = JsonResponse({"error": "not found"}, status=404)
    response["Cache-Control"] = "no-store"
    response["Access-Control-Allow-Origin"] = "*"
    return response


@require_GET
def testimony_index(request: HttpRequest) -> HttpResponse:
    """Expose metadata only for records still eligible under the shared gate."""
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        with connections[settings.PUBLIC_READ_DATABASE].cursor() as cursor:
            cursor.execute("select public_id from archive_public_testimony")
            ids = sorted((row[0] for row in cursor.fetchall()), key=int)
        entries = [
            index_entry(
                public_record_by_id(public_id, using=settings.PUBLIC_READ_DATABASE)
            )
            for public_id in ids
        ]
    response = JsonResponse({"format_version": 0, "testimonies": entries})
    response["Cache-Control"] = "no-store"
    response["Access-Control-Allow-Origin"] = "*"
    return response


@require_GET
def withdrawals_data(request: HttpRequest) -> HttpResponse:
    """Expose only identifiers and published edition IDs for withdrawals."""
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        with connections[settings.PUBLIC_READ_DATABASE].cursor() as cursor:
            cursor.execute(
                "select public_id, edition_id from archive_public_withdrawal_editions"
            )
            rows = cursor.fetchall()
        by_id: dict[str, set[str]] = {}
        for public_id, edition_id in rows:
            by_id.setdefault(public_id, set()).add(edition_id)
        withdrawals = [
            {"public_id": public_id, "editions": sorted(by_id[public_id])}
            for public_id in sorted(by_id, key=int)
        ]
    response = JsonResponse(
        {
            "format_version": 0,
            "generated_on": timezone.now().date().isoformat(),
            "withdrawals": withdrawals,
        }
    )
    response["Cache-Control"] = "no-store"
    response["Access-Control-Allow-Origin"] = "*"
    return response
