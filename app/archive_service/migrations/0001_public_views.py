from django.db import migrations


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("core", "0015_revision_search_text"),
        ("privacy_service", "0005_withdrawalconfirmation_account_and_more"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                create view archive_public_testimony as
                select t.public_id, (t.published_at at time zone 'utc')::date as published_on,
                       extract(year from t.received_at at time zone 'utc')::integer as edition_period,
                       t.licence, r.body, r.search_text, r.language, r.revision_number,
                       (r.live_at at time zone 'utc')::date as live_on,
                       r.identity_mode, r.display_name, r.country, r.region,
                       r.profession, r.activity_domain, r.organization,
                       r.organization_type, r.link, r.authorship_uses,
                       r.authorship_partial, r.authorship_uses_note,
                       r.authorship_provider, r.authorship_product,
                       r.authorship_model, r.authorship_model_version,
                       r.authorship_mode_or_setting, r.authorship_inputs,
                       r.authorship_workflow, r.authorship_changes_after,
                       r.authorship_comment, r.relationship_to_ai,
                       r.ai_use_frequency, r.attitude, r.tools_used,
                       r.prediction, r.prediction_horizon
                from core_testimony t
                join core_revision r on r.id = t.archived_revision_id and r.testimony_id = t.id
                join core_consentrecord c on c.revision_id = r.id and c.testimony_id = t.id
                where t.state = 'published'
                  and t.active_legal_hold_id is null
                  and t.contributor_hiding is null
                  and t.public_id ~ '^[1-9][0-9]*$'
                  and t.licence = 'CC-BY-4.0'
                  and t.published_at is not null and t.received_at is not null
                  and r.state = 'approved' and r.body is not null and r.body <> ''
                  and r.language is not null and r.revision_number is not null and r.live_at is not null
                  and r.identity_mode in ('anonymous', 'pseudonymous', 'named')
                  and ((r.identity_mode = 'anonymous' and r.display_name is null)
                       or (r.identity_mode in ('named', 'pseudonymous') and r.display_name is not null))
                  and c.declared_age_band in ('under-16', '16-or-over')
                  and (c.declared_age_band <> 'under-16'
                       or (r.identity_mode <> 'named' and r.link is null
                           and r.organization is null and r.organization_type is null and r.region is null))
                  and (c.declared_age_band <> 'under-16'
                       or (c.parental_consent_at is not null and c.parent_withdrawal_token_hash is not null)
                       or exists (
                           select 1 from core_consentrecord earlier
                           join core_revision prior on prior.id = earlier.revision_id
                           where earlier.testimony_id = t.id and prior.testimony_id = t.id
                             and earlier.parental_consent_at is not null
                             and earlier.parent_withdrawal_token_hash is not null
                             and prior.live_at is not null and prior.sequence < r.sequence
                       ))
                  and not exists (
                      select 1 from privacy_service_withdrawalrequest w
                      where w.testimony_id = t.id and w.blocked = true
                  );
                create view archive_public_timeline as
                select p.public_id, r.revision_number,
                       (r.live_at at time zone 'utc')::date as live_on, r.summary
                from archive_public_testimony p
                join core_testimony t on t.public_id = p.public_id
                join core_revision current_revision on current_revision.id = t.archived_revision_id
                join core_revision r on r.testimony_id = t.id
                where r.revision_number is not null and r.live_at is not null
                  and r.revision_number <= current_revision.revision_number;
                create view archive_public_withdrawn as
                select public_id from core_testimony
                where state = 'withdrawn' and public_id ~ '^[1-9][0-9]*$';
                create view archive_public_withdrawal_editions as
                select distinct w.public_id, release.edition_id
                from archive_public_withdrawn w
                join core_testimony t on t.public_id = w.public_id
                join privacy_service_editionmembership m on m.testimony_id = t.id
                join privacy_service_editionrelease release on release.id = m.release_id
                where release.state in ('published', 'blocked', 'superseded');
            """,
            reverse_sql="""
                drop view archive_public_withdrawal_editions;
                drop view archive_public_withdrawn;
                drop view archive_public_timeline;
                drop view archive_public_testimony;
            """,
        ),
    ]
