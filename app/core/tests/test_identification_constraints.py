from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.models import IdentificationRecord

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize(
    ("kind", "created_offset"),
    [
        ("unknown", None),
        ("account", None),
        ("account", 1),
        ("create", -1),
        ("edit", 0),
        ("delete", 0),
    ],
)
def test_identification_rejects_invalid_kind_and_creation_time(
    kind: str, created_offset: int | None
) -> None:
    now = timezone.now()
    with pytest.raises(IntegrityError), transaction.atomic():
        IdentificationRecord.objects.create(
            kind=kind,
            email="person@example.org",
            at=now,
            account_created_at=now + timedelta(seconds=created_offset)
            if created_offset is not None
            else None,
        )


def test_identification_allows_account_closure_after_creation() -> None:
    now = timezone.now()
    record = IdentificationRecord.objects.create(
        kind="account",
        email="person@example.org",
        at=now,
        account_created_at=now - timedelta(days=1),
    )
    assert record.pk is not None
