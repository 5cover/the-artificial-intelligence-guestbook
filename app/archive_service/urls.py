from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("<str:locale>/", views.home, name="localized-home"),
    path("<str:locale>/testimonies", views.listing, name="testimony-listing"),
    path("data/testimonies.json", views.testimony_index, name="testimony-index"),
    path("data/withdrawals.json", views.withdrawals_data, name="withdrawals-data"),
    path("testimonies/<str:public_id>", views.testimony, name="testimony"),
    path(
        "data/testimonies/<str:public_id>.json",
        views.testimony_data,
        name="testimony-data",
    ),
    path(
        "<str:locale>/testimonies/<str:public_id>",
        views.testimony,
        name="localized-testimony",
    ),
]
