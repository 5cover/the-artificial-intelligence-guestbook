from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("recovery_service", "0001_initial")]
    operations = [
        migrations.RunSQL(
            "create sequence recovery_journal_order_seq as bigint",
        ),
        migrations.RunSQL(
            "create sequence recovery_public_id_seq as bigint",
        ),
        migrations.RunSQL(
            "create table recovery_revision_floor "
            "(testimony_id bigint primary key, revision_floor bigint not null "
            "check (revision_floor > 0))",
        ),
    ]
