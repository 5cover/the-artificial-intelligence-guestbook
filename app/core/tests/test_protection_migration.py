from uuid import uuid4

import pytest
from django.db import connection, connections
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

pytestmark = pytest.mark.django_db(transaction=True)


def test_model_state_has_no_unrecorded_migration() -> None:
    from django.core.management import call_command

    call_command("makemigrations", check=True, dry_run=True, verbosity=0)


def test_protection_and_notification_history_migrate_without_inventing_outcomes() -> (
    None
):
    with connection.cursor() as cursor:
        cursor.execute("select current_database()")
        test_database = cursor.fetchone()[0]
    assert test_database == connection.settings_dict["NAME"]
    assert test_database.startswith("test_")

    database_name = f"test_protection_{uuid4().hex[:16]}"
    quoted_name = connection.ops.quote_name(database_name)
    original = connections["default"]
    created = False
    swapped = False

    try:
        with connection.cursor() as cursor:
            cursor.execute(f"create database {quoted_name}")
        created = True
        rehearsal = original.copy(alias="default")
        rehearsal.settings_dict["NAME"] = database_name
        connections["default"] = rehearsal
        swapped = True
        alias = "default"
        executor = MigrationExecutor(rehearsal)
        old_targets = [
            ("core", "0020_publication_protection"),
            ("privacy_service", "0005_withdrawalconfirmation_account_and_more"),
            ("archive_service", "0001_public_views"),
            (
                "notifications",
                "0003_remove_outcomemessage_outcome_template_valid_and_more",
            ),
        ]
        executor.migrate(old_targets)
        old_apps = executor.loader.project_state(old_targets).apps
        testimony_model = old_apps.get_model("core", "Testimony")
        request_model = old_apps.get_model("privacy_service", "WithdrawalRequest")
        message_model = old_apps.get_model("notifications", "OutcomeMessage")
        testimony = testimony_model.objects.using(alias).create(state="submitted")
        now = timezone.now()
        blocked = request_model.objects.using(alias).create(
            testimony_id=testimony.pk,
            scope="testimony",
            requested_at=now,
            verified_at=now,
            blocked=True,
        )
        request_model.objects.using(alias).create(
            testimony_id=testimony.pk, scope="testimony", requested_at=now
        )
        request_model.objects.using(alias).create(
            scope="account", requested_at=now, verified_at=now, blocked=True
        )
        historic_messages = [
            ("parental_expired_edit", "pending", "account"),
            ("parental_expired_submission", "claimed", "account"),
            ("moderation_statement", "sent", "account"),
            ("report_received", "ambiguous", "reporter"),
            ("report_urgent_alert", "failed", "custodian"),
        ]
        for template, state, _kind in historic_messages:
            message_model.objects.using(alias).create(
                template=template, state=state, locale="en", created_at=now
            )

        executor = MigrationExecutor(rehearsal)
        latest = executor.loader.graph.leaf_nodes()
        executor.migrate(latest)
        apps = executor.loader.project_state(latest).apps
        protection_model = apps.get_model("core", "PublicationProtection")
        message_model = apps.get_model("notifications", "OutcomeMessage")
        migrated_messages = list(
            message_model.objects.using(alias)
            .order_by("pk")
            .values_list("template", "state", "recipient_kind", "withheld_reason")
        )
        assert migrated_messages == [(*message, None) for message in historic_messages]
        assert (
            not message_model.objects.using(alias)
            .exclude(service_case_id=None)
            .exists()
        )
        assert list(
            message_model.objects.using(alias)
            .order_by("pk")
            .values_list("attempts", "failure", "failure_reason")
        ) == [(None, None, None)] * len(historic_messages)
        protections = list(
            protection_model.objects.using(alias).values_list(
                "testimony_id", "source_kind", "source_id"
            )
        )
        assert protections == [(testimony.pk, "withdrawal", blocked.pk)]
        with rehearsal.cursor() as cursor:
            cursor.execute(
                "select pg_get_viewdef('archive_public_testimony'::regclass)"
            )
            view_definition = cursor.fetchone()[0]
            cursor.execute(
                "select pg_get_viewdef('core_publication_eligibility'::regclass)"
            )
            eligibility_definition = cursor.fetchone()[0]
        assert "core_publication_eligibility" in view_definition
        assert "core_publicationprotection" in eligibility_definition
        assert "privacy_service_withdrawalrequest" not in eligibility_definition
        before_eligibility = [node for node in latest if node[0] != "core"] + [
            ("core", "0020_publication_protection")
        ]
        executor = MigrationExecutor(rehearsal)
        executor.migrate(before_eligibility)
        with rehearsal.cursor() as cursor:
            cursor.execute(
                "select pg_get_viewdef('archive_public_testimony'::regclass)"
            )
            assert "core_publicationprotection" in cursor.fetchone()[0]
            cursor.execute("select to_regclass('core_publication_eligibility')")
            assert cursor.fetchone() == (None,)
        MigrationExecutor(rehearsal).migrate(latest)
    finally:
        if swapped:
            rehearsal.close()
            connections["default"] = original
        if created:
            with original.cursor() as cursor:
                cursor.execute(f"drop database {quoted_name}")
