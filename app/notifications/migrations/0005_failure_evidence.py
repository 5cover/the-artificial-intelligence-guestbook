from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("notifications", "0004_recipient_and_withholding")]

    operations = [
        migrations.AddField(
            model_name="outcomemessage",
            name="attempts",
            field=models.PositiveIntegerField(null=True),
        ),
        migrations.AlterField(
            model_name="outcomemessage",
            name="attempts",
            field=models.PositiveIntegerField(default=0, null=True),
        ),
        migrations.AddField(
            model_name="outcomemessage",
            name="failure",
            field=models.CharField(max_length=10, null=True),
        ),
        migrations.AddField(
            model_name="outcomemessage",
            name="failure_reason",
            field=models.CharField(max_length=20, null=True),
        ),
        migrations.AddConstraint(
            model_name="outcomemessage",
            constraint=models.CheckConstraint(
                condition=models.Q(failure__isnull=True)
                | models.Q(failure__in=["transient", "permanent"]),
                name="outcome_failure_valid",
            ),
        ),
    ]
