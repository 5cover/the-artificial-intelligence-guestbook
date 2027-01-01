from unittest.mock import patch

import pytest
from django.db import connection, transaction
from django.utils import timezone

from archive_service.projection import ProjectionRefused, public_record
from archive_service.tests.test_capture import published
from core.models import ConsentRecord, Revision
from core.moderation import return_candidate
from core.operations import _moderation_notice_visibility
from notifications.models import OutcomeMessage

pytestmark = pytest.mark.django_db(transaction=True)


def test_public_view_excludes_internal_identifier_and_private_view_is_not_public() -> (
    None
):
    with connection.cursor() as cursor:
        cursor.execute("select * from archive_public_testimony limit 0")
        assert "testimony_id" not in {column.name for column in cursor.description}
        cursor.execute(
            "select exists (select 1 from pg_class c, "
            "lateral aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
            "where c.oid = 'core_publication_eligibility'::regclass "
            "and a.grantee = 0 and a.privilege_type = 'SELECT')"
        )
        assert cursor.fetchone() == (False,)


@pytest.mark.parametrize(
    "condition", ["valid", "no_consent", "no_public_id", "bad_authorship", "hidden"]
)
def test_lifecycle_and_public_projection_agree(condition: str) -> None:
    testimony = published()
    revision = testimony.archived_revision
    assert revision is not None
    if condition == "no_consent":
        ConsentRecord.objects.filter(revision=revision).delete()
    elif condition == "no_public_id":
        testimony.public_id = None
        testimony.save(update_fields=["public_id"])
    elif condition == "bad_authorship":
        revision.authorship_uses = []
        revision.authorship_partial = False
        revision.save(update_fields=["authorship_uses", "authorship_partial"])
    elif condition == "hidden":
        testimony.contributor_hiding = "manual"
        testimony.save(update_fields=["contributor_hiding"])
    with transaction.atomic():
        visible = _moderation_notice_visibility(testimony)
        if condition == "valid":
            assert public_record(testimony)["public_id"] == "1"
        else:
            with pytest.raises(ProjectionRefused):
                public_record(testimony)
        with connection.cursor() as cursor:
            cursor.execute("select count(*) from archive_public_testimony")
            listed = cursor.fetchone()[0]
    assert visible is (condition == "valid")
    assert listed == int(visible)


@pytest.mark.parametrize("remove_consent", [False, True])
def test_return_records_visibility_from_the_decision_transaction(
    remove_consent: bool,
) -> None:
    testimony = published()
    if remove_consent:
        ConsentRecord.objects.filter(revision=testimony.archived_revision).delete()
    candidate = Revision.objects.create(
        testimony=testimony, sequence=2, state="pending", submitted_at=timezone.now()
    )
    ConsentRecord.objects.create(
        testimony=testimony,
        revision=candidate,
        declared_age_band="16-or-over",
        publication_consent_at=timezone.now(),
        consent_locale="en",
    )
    with patch("notifications.service.transaction.on_commit"):
        record = return_candidate(
            testimony.pk,
            candidate.pk,
            "moderator",
            "Please clarify.",
            None,
            hide_baseline=False,
            prepare_hide=lambda _testimony, _revision: None,
            dispatch=lambda _message: None,
        )
    assert OutcomeMessage.objects.get(moderation_record=record).public_at_decision is (
        not remove_consent
    )
