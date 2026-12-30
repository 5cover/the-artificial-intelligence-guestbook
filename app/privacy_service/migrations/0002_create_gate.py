from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor
from django.db.migrations.state import StateApps


def create_gate(apps: StateApps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    gate = apps.get_model("privacy_service", "EditionGate")
    gate.objects.using(schema_editor.connection.alias).get_or_create(pk=1)


class Migration(migrations.Migration):
    dependencies = [("privacy_service", "0001_initial")]
    operations = [migrations.RunPython(create_gate, migrations.RunPython.noop)]
