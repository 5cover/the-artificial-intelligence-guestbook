from django.urls import path, re_path

from reports import views

app_name = "reports"

urlpatterns = [
    re_path(
        r"^testimonies/(?P<public_id>[1-9][0-9]*)/report$", views.report, name="report"
    ),
    path("report/confirm/<str:token>", views.confirm, name="confirm"),
]
