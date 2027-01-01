from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor
from django.db.migrations.state import StateApps


def backfill_publication_protection(
    apps: StateApps, schema_editor: BaseDatabaseSchemaEditor
) -> None:
    withdrawal_request = apps.get_model("privacy_service", "WithdrawalRequest")
    protection = apps.get_model("core", "PublicationProtection")
    alias = schema_editor.connection.alias
    requests = withdrawal_request.objects.using(alias).filter(
        blocked=True, testimony_id__isnull=False
    )
    protection.objects.using(alias).bulk_create(
        [
            protection(
                testimony_id=testimony_id,
                source_kind="withdrawal",
                source_id=request_id,
            )
            for request_id, testimony_id in requests.values_list("pk", "testimony_id")
        ]
    )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0020_publication_protection"),
        ("privacy_service", "0005_withdrawalconfirmation_account_and_more"),
    ]

    operations = [migrations.RunPython(backfill_publication_protection)]
