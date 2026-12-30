from django.urls import include, path

urlpatterns = [
    path("", include("accounts.urls", namespace="accounts")),
    path("", include("archive_service.urls")),
]
