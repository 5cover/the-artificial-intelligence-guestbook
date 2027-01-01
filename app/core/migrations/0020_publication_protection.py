import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0019_remove_consentrecord_licence_grant_version_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="PublicationProtection",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("source_kind", models.CharField(max_length=30)),
                ("source_id", models.PositiveBigIntegerField()),
                (
                    "testimony",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="core.testimony",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("testimony", "source_kind", "source_id"),
                        name="publication_protection_source_unique",
                    )
                ]
            },
        ),
    ]
