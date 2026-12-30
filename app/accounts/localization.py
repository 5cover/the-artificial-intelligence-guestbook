"""Activate the explicit URL language for the duration of a request."""

from collections.abc import Callable
from functools import wraps

from django.http import HttpRequest, HttpResponse
from django.utils import translation


def localized(view: Callable[..., HttpResponse]) -> Callable[..., HttpResponse]:
    """Use the URL locale for lazy form errors without changing account preference."""

    @wraps(view)
    def wrapped(request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        locale = kwargs.get("locale", translation.get_language())
        if locale not in {"en", "fr"}:
            return view(request, *args, **kwargs)
        kwargs["locale"] = locale
        with translation.override(locale):
            return view(request, *args, **kwargs)

    return wrapped
