"""Preserve the public identifier contract during locale negotiation."""

import re

from django.http import HttpRequest
from django.http.response import HttpResponseBase
from django.middleware.locale import LocaleMiddleware
from django.utils import translation
from django.utils.cache import patch_vary_headers


class GuestbookLocaleMiddleware(LocaleMiddleware):
    """Keep neutral testimony 404s instead of redirecting them to a locale.

    Django normally redirects an unprefixed 404 whenever a localized route
    exists. The permanent neutral testimony URL must instead expose the same
    missing or withdrawn status as the localized URL.
    """

    def process_response(
        self, request: HttpRequest, response: HttpResponseBase
    ) -> HttpResponseBase:
        if response.status_code == 404 and re.fullmatch(
            r"/testimonies/[^/]+", request.path_info
        ):
            patch_vary_headers(response, ("Accept-Language",))
            language = translation.get_language()
            if language is not None:
                response.headers.setdefault("Content-Language", language)
            return response
        return super().process_response(request, response)
