create table publication_slice_testimony (
    id bigint generated always as identity primary key,
    case_locator uuid not null unique,
    contributor_email text not null unique,
    contributor_locale text not null check (contributor_locale in ('en', 'fr')),
    received_at timestamptz not null,
    active_hold bigint,
    baseline uuid,
    public_id text unique check (public_id ~ '^[1-9][0-9]*$'),
    published_at timestamptz,
    check ((public_id is null) = (published_at is null)),
    check ((public_id is null) = (baseline is null))
);

create sequence publication_slice_public_id_seq as bigint;

create table publication_slice_revision (
    locator uuid primary key,
    testimony_id bigint not null references publication_slice_testimony,
    sequence integer not null check (sequence > 0),
    body text not null check (length(body) between 1 and 50000),
    language text not null,
    revision_number integer check (revision_number = 1),
    live_at timestamptz,
    unique (testimony_id, sequence),
    unique (testimony_id, locator),
    unique (testimony_id, revision_number),
    check ((revision_number is null) = (live_at is null))
);

alter table publication_slice_testimony
    add foreign key (id, baseline) references publication_slice_revision (testimony_id, locator);

create table publication_slice_moderation (
    id bigint generated always as identity primary key,
    testimony_id bigint not null references publication_slice_testimony,
    revision uuid not null,
    actor text not null,
    decision text not null check (decision in ('approve', 'quarantine')),
    decided_at timestamptz not null,
    foreign key (testimony_id, revision) references publication_slice_revision (testimony_id, locator),
    unique (testimony_id, id),
    unique (revision, decision)
);

alter table publication_slice_testimony
    add foreign key (id, active_hold) references publication_slice_moderation (testimony_id, id);

create table publication_slice_consent (
    revision uuid primary key references publication_slice_revision,
    publication_consent_at timestamptz not null,
    licence_grant_version text not null,
    terms_version text not null,
    privacy_notice_version text not null,
    consent_locale text not null check (consent_locale in ('en', 'fr')),
    declared_age_band text not null check (declared_age_band = 'under-16'),
    consent_path text not null check (consent_path = 'parental'),
    parental_consent_at timestamptz,
    parental_method text check (parental_method = 'email-link'),
    withdrawal_digest bytea unique,
    check ((parental_consent_at is null) = (parental_method is null)),
    check ((parental_consent_at is null) = (withdrawal_digest is null))
);

create table publication_slice_parent_request (
    revision uuid primary key references publication_slice_revision,
    email text not null,
    token_digest bytea not null unique,
    sent_at timestamptz not null,
    expires_at timestamptz not null,
    check (expires_at > sent_at)
);

create table publication_slice_message_intent (
    revision uuid not null references publication_slice_revision,
    message text not null check (message in ('approval-awaiting-parent', 'first-publication')),
    locale text not null check (locale in ('en', 'fr')),
    primary key (revision, message)
);

create view publication_slice_public as
select t.public_id, r.body, r.language, r.revision_number,
       (r.live_at at time zone 'UTC')::date as live_on,
       (t.published_at at time zone 'UTC')::date as published_on,
       extract(year from t.received_at at time zone 'UTC')::integer as edition_period
from publication_slice_testimony t
join publication_slice_revision r on (r.testimony_id, r.locator) = (t.id, t.baseline)
join publication_slice_moderation m on m.revision = r.locator and m.decision = 'approve'
join publication_slice_consent c on c.revision = r.locator and c.parental_consent_at is not null
where t.public_id is not null and t.active_hold is null and r.live_at is not null;
