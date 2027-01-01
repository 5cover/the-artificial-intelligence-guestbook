from django.urls import path

from backoffice import views

app_name = "backoffice"

urlpatterns = [
    path("", views.queue, name="queue"),
    path("sign-in/", views.login, name="login"),
    path("sign-out/", views.logout, name="logout"),
    path("candidate/<int:revision_id>/", views.candidate, name="candidate"),
    path("scheduled/<int:decision_id>/", views.scheduled, name="scheduled"),
    path("tray/", views.tray, name="tray"),
    path("report-case/<int:case_id>/", views.report_case, name="report-case"),
    path("notifications/", views.notifications, name="notifications"),
    path(
        "notifications/<int:message_id>/retry/",
        views.retry_notification,
        name="retry-notification",
    ),
]
