"""Lifecycle-owned authorization for moderating submitted revisions."""

from django.db.models import Exists, F, OuterRef, Q, QuerySet

from core.domain import OperationRefused
from core.models import ConsentRecord, Revision


def parentally_authorized_candidates() -> QuerySet[Revision]:
    standing = ConsentRecord.objects.filter(
        testimony_id=OuterRef("testimony_id"),
        revision__testimony_id=OuterRef("testimony_id"),
        revision__sequence__lt=OuterRef("sequence"),
        revision__live_at__isnull=False,
        parental_consent_at__isnull=False,
        parent_withdrawal_token_hash__isnull=False,
    )
    return (
        Revision.objects.annotate(_standing_authorization=Exists(standing))
        .filter(consent__testimony_id=F("testimony_id"))
        .filter(
            Q(consent__declared_age_band="16-or-over")
            | Q(
                consent__declared_age_band="under-16",
                consent__parental_consent_at__isnull=False,
                consent__parent_withdrawal_token_hash__isnull=False,
            )
            | Q(consent__declared_age_band="under-16", _standing_authorization=True)
        )
    )


def require_review_authorization(revision: Revision) -> None:
    if not parentally_authorized_candidates().filter(pk=revision.pk).exists():
        raise OperationRefused("candidate requires parental authorization")
