"""Enforce ownership of selected revisions and moderation references."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0017_identificationrecord_identification_kind_valid_and_more")
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                alter table core_revision
                    add constraint core_revision_id_testimony_unique unique (id, testimony_id);
                alter table core_moderationrecord
                    add constraint core_moderation_id_testimony_unique unique (id, testimony_id),
                    add constraint core_moderation_id_revision_unique unique (id, revision_id);
                alter table core_testimony
                    add constraint core_baseline_same_testimony
                    foreign key (archived_revision_id, id)
                    references core_revision (id, testimony_id) deferrable initially deferred,
                    add constraint core_hold_same_testimony
                    foreign key (active_legal_hold_id, id)
                    references core_moderationrecord (id, testimony_id) deferrable initially deferred;
                alter table core_consentrecord
                    add constraint core_consent_same_testimony
                    foreign key (revision_id, testimony_id)
                    references core_revision (id, testimony_id) deferrable initially deferred;
                alter table core_revision
                    add constraint core_review_same_revision
                    foreign key (review_record_id, id)
                    references core_moderationrecord (id, revision_id) deferrable initially deferred;
            """,
            reverse_sql="""
                alter table core_revision drop constraint core_review_same_revision;
                alter table core_consentrecord drop constraint core_consent_same_testimony;
                alter table core_testimony drop constraint core_hold_same_testimony;
                alter table core_testimony drop constraint core_baseline_same_testimony;
                alter table core_moderationrecord drop constraint core_moderation_id_revision_unique;
                alter table core_moderationrecord drop constraint core_moderation_id_testimony_unique;
                alter table core_revision drop constraint core_revision_id_testimony_unique;
            """,
        )
    ]
