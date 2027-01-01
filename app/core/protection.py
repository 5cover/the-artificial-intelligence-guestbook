"""Lifecycle-owned publication protection for exact external causes."""

from django.db.models import QuerySet

from core.models import PublicationProtection


def set_protection(testimony_id: int, source_kind: str, source_id: int) -> None:
    """Set one protection while the caller holds the testimony lock."""
    PublicationProtection.objects.get_or_create(
        testimony_id=testimony_id, source_kind=source_kind, source_id=source_id
    )


def is_protected(testimony_id: int) -> bool:
    return PublicationProtection.objects.filter(testimony_id=testimony_id).exists()


def protected_testimony_ids() -> QuerySet[PublicationProtection, int]:
    return PublicationProtection.objects.values_list("testimony_id", flat=True)
