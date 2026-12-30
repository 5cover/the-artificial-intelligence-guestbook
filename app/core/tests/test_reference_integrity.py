"""Database ownership constraints protect against cross-testimony references."""

import pytest
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from core.models import Account, ConsentRecord, ModerationRecord, Revision, Testimony

pytestmark = pytest.mark.django_db(transaction=True)


def test_related_records_cannot_cross_testimony_or_revision() -> None:
    now = timezone.now()
    first_account = Account.objects.create(email="first@example.org")
    second_account = Account.objects.create(email="second@example.org")
    first = Testimony.objects.create(account=first_account, received_at=now)
    second = Testimony.objects.create(account=second_account, received_at=now)
    revision = Revision.objects.create(testimony=first, sequence=1, submitted_at=now)
    other_revision = Revision.objects.create(
        testimony=second, sequence=1, submitted_at=now
    )
    hold = ModerationRecord.objects.create(
        testimony=first, decision="quarantine", actor="mod", decided_at=now
    )
    review = ModerationRecord.objects.create(
        testimony=first,
        revision=revision,
        decision="approve",
        actor="mod",
        decided_at=now,
    )

    def check_constraints() -> None:
        with connection.cursor() as cursor:
            cursor.execute("set constraints all immediate")

    with pytest.raises(IntegrityError), transaction.atomic():
        Testimony.objects.filter(pk=second.pk).update(archived_revision=revision)
        check_constraints()
    with pytest.raises(IntegrityError), transaction.atomic():
        Testimony.objects.filter(pk=second.pk).update(active_legal_hold=hold)
        check_constraints()
    with pytest.raises(IntegrityError), transaction.atomic():
        ConsentRecord.objects.create(
            testimony=second,
            revision=revision,
            declared_age_band="16-or-over",
            publication_consent_at=now,
            licence_grant_version="1",
            terms_version="1",
            privacy_notice_version="1",
        )
        check_constraints()
    with pytest.raises(IntegrityError), transaction.atomic():
        Revision.objects.filter(pk=other_revision.pk).update(review_record=review)
        check_constraints()
