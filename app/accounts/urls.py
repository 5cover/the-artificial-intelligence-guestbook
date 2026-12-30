from django.urls import path

from accounts import views
from accounts.localization import localized

app_name = "accounts"

urlpatterns = [
    path("sign-in/", localized(views.sign_in), name="sign_in"),
    path(
        "sign-in/confirm/<str:token>/",
        localized(views.confirm_sign_in),
        name="confirm_sign_in",
    ),
    path("account/", localized(views.account), name="account"),
    path("sign-out/", localized(views.sign_out), name="sign_out"),
    path("language/", localized(views.choose_language), name="choose_language"),
]

from accounts import submission_views  # noqa: E402

urlpatterns += [
    path(
        "account/submit/",
        localized(submission_views.submit),
        name="submit",
    )
]

from accounts import parent_views  # noqa: E402

urlpatterns += [
    path(
        "parent/confirm/<str:token>/",
        localized(parent_views.parental_confirmation),
        name="parental_confirmation",
    )
]

urlpatterns += [path("account/edit/", localized(submission_views.edit), name="edit")]
urlpatterns += [
    path(
        "account/parent/resend/",
        localized(parent_views.resend_parental_link),
        name="resend_parental_link",
    )
]
urlpatterns += [
    path(
        "parent/withdraw/<str:token>/",
        localized(parent_views.parental_withdrawal),
        name="parental_withdrawal",
    )
]
from accounts import privacy_views  # noqa: E402

urlpatterns += [
    path(
        "account/privacy/<str:action>/",
        localized(privacy_views.privacy_request),
        name="privacy_request",
    ),
    path(
        "privacy/confirm/<str:token>/",
        localized(privacy_views.privacy_confirmation),
        name="privacy_confirmation",
    ),
]
