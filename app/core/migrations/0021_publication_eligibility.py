from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0020_publication_protection"),
        ("archive_service", "0002_publication_protection_view"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                create view core_publication_eligibility as
                select t.id as testimony_id, t.public_id, (t.published_at at time zone 'utc')::date as published_on,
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
                  and (r.authorship_uses is null or
                       (cardinality(r.authorship_uses) > 0 and r.authorship_partial is not null))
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
                      select 1 from core_publicationprotection p
                      where p.testimony_id = t.id
                  );

                revoke all on core_publication_eligibility from public;
                create or replace view archive_public_testimony as
                select public_id, published_on, edition_period, licence, body, search_text,
                       language, revision_number, live_on, identity_mode, display_name,
                       country, region, profession, activity_domain, organization,
                       organization_type, link, authorship_uses, authorship_partial,
                       authorship_uses_note, authorship_provider, authorship_product,
                       authorship_model, authorship_model_version, authorship_mode_or_setting,
                       authorship_inputs, authorship_workflow, authorship_changes_after,
                       authorship_comment, relationship_to_ai, ai_use_frequency, attitude,
                       tools_used, prediction, prediction_horizon
                from core_publication_eligibility;
            """,
            reverse_sql="""
                create or replace view archive_public_testimony as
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
                      select 1 from core_publicationprotection p
                      where p.testimony_id = t.id
                  );

                drop view core_publication_eligibility;
            """,
        ),
    ]
