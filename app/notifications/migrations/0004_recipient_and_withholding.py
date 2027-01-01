from django.db import migrations, models
from django.db.backends.base.schema import BaseDatabaseSchemaEditor
from django.db.migrations.state import StateApps


def backfill_recipients(
    apps: StateApps, schema_editor: BaseDatabaseSchemaEditor
) -> None:
    messages = apps.get_model("notifications", "OutcomeMessage").objects.using(
        schema_editor.connection.alias
    )
    messages.filter(template="report_received").update(recipient_kind="reporter")
    messages.filter(template="report_urgent_alert").update(recipient_kind="custodian")
    messages.filter(
        template__in=[
            "parental_expired_edit",
            "parental_expired_submission",
            "moderation_statement",
        ]
    ).update(recipient_kind="account")
    if messages.filter(recipient_kind__isnull=True).exists():
        raise RuntimeError("unknown message template during recipient backfill")


class Migration(migrations.Migration):
    dependencies = [
        ("notifications", "0003_remove_outcomemessage_outcome_template_valid_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="outcomemessage",
            name="recipient_kind",
            field=models.CharField(max_length=12, null=True),
        ),
        migrations.AddField(
            model_name="outcomemessage",
            name="withheld_reason",
            field=models.CharField(max_length=20, null=True),
        ),
        migrations.RunPython(backfill_recipients, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="outcomemessage",
            name="recipient_kind",
            field=models.CharField(max_length=12),
        ),
        migrations.RemoveConstraint(
            model_name="outcomemessage", name="outcome_state_valid"
        ),
        migrations.AddConstraint(
            model_name="outcomemessage",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    state__in=[
                        "pending",
                        "claimed",
                        "sent",
                        "ambiguous",
                        "failed",
                        "withheld",
                    ]
                ),
                name="outcome_state_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="outcomemessage",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    recipient_kind__in=["account", "closure", "reporter", "custodian"]
                ),
                name="outcome_recipient_kind_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="outcomemessage",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(
                        state="withheld",
                        withheld_reason__isnull=False,
                        withheld_reason__in=["no-contact", "recipient-erased"],
                    )
                    | (
                        ~models.Q(state="withheld")
                        & models.Q(withheld_reason__isnull=True)
                    )
                ),
                name="outcome_withheld_reason_valid",
            ),
        ),
    ]
