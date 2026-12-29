"""Synthetic route adapters, not mounted in the prototype or production."""

from collections.abc import Callable
from typing import cast
from uuid import UUID

from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils.cache import patch_vary_headers
from django.utils.decorators import method_decorator
from django.utils.translation import get_language_from_request
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import (
    require_http_methods,
    require_POST,
    require_safe,
)

from testimonies.rendering import render as prototype_markdown_renderer

from .domain import PublicationRefused
from .operations import JournalUnavailable, Moderator, Publication
from .public import PublicTestimony

render_markdown = cast(Callable[[str], str], prototype_markdown_renderer)


class PublicationViews:
    def __init__(
        self,
        publication: Callable[[], Publication],
        read: Callable[[str], PublicTestimony | None],
    ) -> None:
        self.publication = publication
        self.read = read

    @method_decorator([never_cache, require_POST, csrf_protect])
    def approve(self, request: HttpRequest, case: UUID) -> HttpResponse:
        moderator_id = request.session.get("publication_proof_moderator")
        if not isinstance(moderator_id, str) or not moderator_id:
            return HttpResponse(status=403)
        try:
            candidate = UUID(request.POST.get("candidate", ""))
        except ValueError:
            return HttpResponse(status=400)
        try:
            public_id = self.publication().approve_candidate(
                Moderator(moderator_id), case, candidate
            )
        except PublicationRefused as refused:
            return JsonResponse({"result": refused.reason}, status=409)
        except JournalUnavailable:
            return JsonResponse({"result": "not-published"}, status=503)
        return (
            JsonResponse({"result": "published", "public_id": public_id})
            if public_id
            else JsonResponse({"result": "awaiting-parent"})
        )

    @method_decorator(
        [never_cache, require_http_methods(["GET", "POST"]), csrf_protect]
    )
    def parent(self, request: HttpRequest, token: str) -> HttpResponse:
        publication = self.publication()
        try:
            if len(token) != 43:
                raise Http404
            if request.method == "POST":
                receipt = publication.confirm_parental_authorization(token)
                response = render(
                    request, "publication_slice/receipt.html", {"receipt": receipt}
                )
            else:
                candidate = publication.preview_parent_request(token)
                response = render(
                    request,
                    "publication_slice/parent.html",
                    {
                        "language": candidate.language,
                        "body_html": render_markdown(candidate.body),
                    },
                )
        except (PublicationRefused, Http404):
            response = HttpResponse("Confirmation unavailable.", status=404)
        except JournalUnavailable:
            response = HttpResponse(
                "Publication did not complete. Try again later.", status=503
            )
        response["Referrer-Policy"] = "no-referrer"
        return response

    @method_decorator([never_cache, require_safe])
    def permalink(
        self, request: HttpRequest, public_id: str, locale: str | None = None
    ) -> HttpResponse:
        testimony = self.read(public_id)
        if testimony is None or locale not in {None, "en", "fr"}:
            return HttpResponse("Not found.", status=404)
        if locale is None:
            preferred = get_language_from_request(request)
            locale = "fr" if preferred == "fr" else "en"
            response = redirect(f"/{locale}/testimonies/{public_id}")
            patch_vary_headers(response, ["Accept-Language"])
            return response
        return render(
            request,
            "publication_slice/testimony.html",
            {
                "testimony": testimony,
                "locale": locale,
                "body_html": render_markdown(testimony.body),
            },
        )

    @method_decorator([never_cache, require_safe])
    def data(self, request: HttpRequest, public_id: str) -> HttpResponse:
        testimony = self.read(public_id)
        response = (
            JsonResponse({"detail": "Not found"}, status=404)
            if testimony is None
            else JsonResponse(testimony.live_record())
        )
        response["Access-Control-Allow-Origin"] = "*"
        return response
