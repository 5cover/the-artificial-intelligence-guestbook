from django.urls import path

from accounts import views

app_name = "accounts"

urlpatterns = [
    path("<str:locale>/sign-in/", views.sign_in, name="sign_in"),
    path(
        "<str:locale>/sign-in/confirm/<str:token>/",
        views.confirm_sign_in,
        name="confirm_sign_in",
    ),
    path("<str:locale>/account/", views.account, name="account"),
    path("<str:locale>/sign-out/", views.sign_out, name="sign_out"),
]

from accounts import submission_views  # noqa: E402

urlpatterns += [
    path("<str:locale>/account/submit/", submission_views.submit, name="submit")
]

from accounts import parent_views  # noqa: E402

urlpatterns += [
    path(
        "<str:locale>/parent/confirm/<str:token>/",
        parent_views.parental_confirmation,
        name="parental_confirmation",
    )
]

urlpatterns += [path("<str:locale>/account/edit/", submission_views.edit, name="edit")]
urlpatterns += [
    path(
        "<str:locale>/account/parent/resend/",
        parent_views.resend_parental_link,
        name="resend_parental_link",
    )
]
urlpatterns += [
    path(
        "<str:locale>/parent/withdraw/<str:token>/",
        parent_views.parental_withdrawal,
        name="parental_withdrawal",
    )
]
from accounts import privacy_views  # noqa: E402

urlpatterns += [
    path(
        "<str:locale>/account/privacy/<str:action>/",
        privacy_views.privacy_request,
        name="privacy_request",
    ),
    path(
        "<str:locale>/privacy/confirm/<str:token>/",
        privacy_views.privacy_confirmation,
        name="privacy_confirmation",
    ),
]
