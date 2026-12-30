from django.urls import path

from reports import views

app_name = "reports"

urlpatterns = [
    path("testimonies/<str:public_id>/report", views.report, name="report"),
    path("report/confirm/<str:token>", views.confirm, name="confirm"),
]
