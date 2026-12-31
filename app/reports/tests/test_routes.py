import pytest
from django.urls import Resolver404, resolve, reverse
from django.utils.translation import override


def test_report_route_accepts_only_canonical_testimony_ids() -> None:
    with override("en"):
        assert reverse("reports:report", args=["12"]) == "/en/testimonies/12/report"
        assert resolve("/en/testimonies/12/report").kwargs["public_id"] == "12"
        for public_id in ("0", "01", "+1", "abc"):
            with pytest.raises(Resolver404):
                resolve(f"/en/testimonies/{public_id}/report")
