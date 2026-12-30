from django.conf.urls.i18n import i18n_patterns
from django.urls import URLPattern, URLResolver, include, path

from archive_service.urls import localized_urlpatterns

urlpatterns: list[URLPattern | URLResolver] = [
    path("", include("archive_service.urls"))
]
urlpatterns += i18n_patterns(
    path("", include("reports.urls", namespace="reports")),
    path("", include("accounts.urls", namespace="accounts")),
    path("", include((localized_urlpatterns, "archive_localized"))),
)
