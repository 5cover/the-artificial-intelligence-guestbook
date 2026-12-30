from django.urls import path

from accounts.localization import localized

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("data/testimonies.json", views.testimony_index, name="testimony-index"),
    path("data/withdrawals.json", views.withdrawals_data, name="withdrawals-data"),
    path("testimonies/<str:public_id>", views.testimony, name="testimony"),
    path(
        "data/testimonies/<str:public_id>.json",
        views.testimony_data,
        name="testimony-data",
    ),
]

localized_urlpatterns = [
    path("", localized(views.home), name="localized-home"),
    path("testimonies", localized(views.listing), name="testimony-listing"),
    path(
        "testimonies/<str:public_id>",
        localized(views.testimony),
        name="localized-testimony",
    ),
]
