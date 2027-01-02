import pytest
from django.core.management import call_command
from django.db import connection

from privacy_service.models import EditionGate

pytestmark = pytest.mark.django_db


def test_model_state_has_no_unrecorded_migration() -> None:
    call_command("makemigrations", check=True, dry_run=True, verbosity=0)


def test_initial_database_includes_publication_and_recovery_primitives() -> None:
    assert EditionGate.objects.filter(pk=1).exists()
    with connection.cursor() as cursor:
        cursor.execute("select pg_get_viewdef('archive_public_testimony'::regclass)")
        assert "core_publication_eligibility" in cursor.fetchone()[0]
        cursor.execute(
            "select pg_get_viewdef('core_publication_eligibility'::regclass)"
        )
        definition = cursor.fetchone()[0]
        assert "core_publicationprotection" in definition
        assert "privacy_service_withdrawalrequest" not in definition
        cursor.execute(
            "select to_regclass('archive_public_timeline'), "
            "to_regclass('archive_public_withdrawn'), "
            "to_regclass('archive_public_withdrawal_editions'), "
            "to_regclass('recovery_journal_order_seq'), "
            "to_regclass('recovery_public_id_seq'), "
            "to_regclass('recovery_revision_floor')"
        )
        assert all(cursor.fetchone())
        cursor.execute(
            "select count(*) from pg_constraint where conname in "
            "('core_baseline_same_testimony', 'core_hold_same_testimony', "
            "'core_consent_same_testimony', 'core_review_same_revision')"
        )
        assert cursor.fetchone() == (4,)
