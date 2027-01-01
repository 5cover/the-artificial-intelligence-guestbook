import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("notifications", "0005_failure_evidence"),
        ("core", "0021_publication_eligibility"),
    ]

    operations = [
        migrations.AddField(
            model_name="outcomemessage",
            name="service_case",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                to="core.operatorcase",
            ),
        ),
    ]
