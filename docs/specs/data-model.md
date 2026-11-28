# Data model and testimony lifecycle

Status: Accepted (2026-11-20; amended 2026-11-28)

Issue: #14

Basis: plan sections 4 to 12, 22 and 33; the [constitution](../constitution/README.md); [ADR 0003](../decisions/0003-email-magic-link-auth.md), [ADR 0006](../decisions/0006-archive-first-replaceable-application.md), [ADR 0009](../decisions/0009-testimony-licensing.md), [ADR 0010](../decisions/0010-stack-django-postgresql.md), [ADR 0013](../decisions/0013-legal-bases-and-minors.md); [identifiers](identifiers.md); [threat model](threat-model.md); [legal research](../research/legal-landscape.md), sections 2 to 4, 10 and 12.

This model is conceptual. It names objects, fields, types, classifications, constraints and transitions, not database tables. The Django implementation (#21) and the archive format (#13) must both conform to it. Field names are given in `snake_case` because they become identifiers in code and in exports.

## 1. Conventions

### 1.1 Field classification

Every field belongs to exactly one class. The class decides where the field may go.

| Class | Meaning | Rendered publicly | Exported to editions | Example |
| --- | --- | --- | --- | --- |
| `public` | Chosen by the contributor or the project for publication | Yes, when the object is published | Yes | testimony text, display name |
| `private` | About the contributor, needed to run the service, never published | No | Never | account email, text awaiting review |
| `operational` | Needed to run, moderate or secure the service | No | Never | moderation notes, rate-limit counters |
| `evidence` | Kept to show that a legal duty or consent was met | No | Never | consent timestamps and text versions |

Rules:

1. Exports and public views are built from an explicit allow-list of `public` fields. Nothing reaches them by default.
2. A field without a class or a type is a defect. An automated test fails if any model field is unclassified, or if a non-`public` field appears in an export or public template (threat model, section 3.6).
3. Changing a field's class or type is a data-model change and is recorded in this document.

### 1.2 Conceptual types

Every field has one of these types or a named structured value defined in the specification. A named structured value contains its own fields; unlike `ref(Object)`, it is not a reference to a separate record. The type fixes the allowed values and their form in editions.

| Type | Values | PostgreSQL | In editions (JSON) |
| --- | --- | --- | --- |
| `id` | Opaque internal identifier, a positive integer | `bigint` identity | Never exported |
| `ref(Object)` | Reference to another object's `id` | `bigint` foreign key | Never exported |
| `public_id` | 8 lowercase Crockford base32 symbols ([identifiers](identifiers.md), section 1.1) | `text`, with a pattern check | String |
| `text(max)` | Unicode text in NFC, line feeds allowed, no other control characters, 1 to `max` code points | `text`, with length and character checks | String |
| `line(max)` | As `text(max)`, but without line feeds and without leading or trailing whitespace | `text`, with checks | String |
| `markdown(max)` | As `text(max)`, interpreted as CommonMark 0.31.2 (section 2.3.1). The stored value is the source text. | `text`, with checks | String, the source text |
| `nat` | Integer, 0 or more | `integer`, with a check | Integer |
| `pos` | Integer, 1 or more | `integer`, with a check | Integer |
| `year` | Gregorian year, 2026 or later | `smallint`, with a check | Integer |
| `bool` | True or false | `boolean` | `true` or `false` |
| `enum(a, b, ...)` | One of the listed codes. Codes are stable, lowercase ASCII with hyphens; labels are localized separately. Used for lifecycle and technical values. | `text`, with an `IN` check | String |
| `enum(Name)` | A value of the named enumeration `Name`, defined once in section 1.5 and reused wherever it appears | `text`, with an `IN` check | String |
| `set(enum)` | A set of codes, without order or duplicates | `text[]`, with checks | Array, sorted, unique items |
| `list(T)` | An ordered list of values of type `T` | `jsonb` or a child table | Array |
| `instant` | A point in time, to the microsecond, in UTC (section 1.3) | `timestamptz` | Never exported |
| `date` | A calendar date in the Gregorian calendar, as a UTC day (section 1.3) | `date` | `YYYY-MM-DD` |
| `email` | An email address, lowercased, validated by the framework's validator | `text`, with a lowercase check | Never exported |
| `url` | An absolute `https` or `http` URL, at most 2,000 characters | `text`, with checks | String |
| `lang` | A BCP 47 language tag in canonical case | `text`, with a pattern check | String |
| `country` | An ISO 3166-1 alpha-2 code, uppercase | `text`, with a pattern check | String |
| `hash` | A keyed hash or digest, as bytes | `bytea` | Lowercase hexadecimal, where exported |

A type followed by `?` is optional: the value may be absent. In PostgreSQL an absent value is `NULL`. In editions it is omitted, never written as `null` (archive format, section 3). A type without `?` is required (`NOT NULL`).

Prefix a type with `unique` followed by a space when no two records of the same object type may have the same value for that field. On an optional type, such as `unique ref(Account)?`, uniqueness applies only to present values; any number of records may omit the field. Do not repeat single-field uniqueness in notes or constraints. Keep uniqueness of a combination of fields in the constraints, since it does not make any member individually unique.

`text`, `line` and `markdown` without a `(max)` use the same format rules but specify no field-specific length limit.

Lengths in `text(max)`, `line(max)` and `markdown(max)` count Unicode code points, not bytes, so that scripts outside ASCII are not penalized. The storage cost of the worst case is bounded anyway: at most 4 bytes per code point, 200 KB for a 50,000-code-point body. A user-perceived character made of several code points (some emoji and combined accents) counts as several.

No field in the model needs a real number. If one ever does, it uses `numeric`, never floating point, so that values survive export and re-import unchanged.

### 1.3 Time

1. Events are stored as instants, never as dates, even where only a date is ever shown. Precision is reduced when data is published or exported, not when it is stored. Instants keep events on the same day in their true order, and give exact times where a dispute or a legal request needs them. The `date` type is kept for calendar concepts that are dates by nature, such as an edition cutoff.
2. Instants are taken from the server's clock, kept synchronized by NTP, and stored in UTC. The database session time zone is UTC.
3. No user time zone is collected or stored. It is not needed to run the service, and it would be one more piece of personal data.
4. A public or exported date derived from an instant, such as the publication date, is the UTC calendar date of that instant. Fields marked "public as a date" are exported under the same name with `_at` replaced by `_on`, for example `published_at` as `published_on`.
5. Public data carries dates, never times of day (threat model, section 3.3). Because a date without a time cannot be converted to another time zone, public pages show the UTC date as is, with "UTC" stated in a tooltip or a note. A testimony published shortly after midnight in Paris therefore carries the previous day's date. The methodology page says so.
6. Private views of the contributor's own account and testimonies show exact instants converted to the browser's time zone, with the UTC value in a tooltip. The conversion happens in the browser and is never sent back.
7. Editions state in their README that every date is a Gregorian calendar date in UTC (archive format, section 2.2).

### 1.4 Constraints

The aim is that invalid states cannot be stored, not merely that the application avoids them.

1. **Within one object:** state-dependent field presence is defined by its presence matrix (section 1.4.1). Other invariants are listed as "Constraints". Implementing these rules as database constraints belongs to the persistence adapter; the specification does not prescribe their SQL expressions or how many checks implement them.
2. **Across rows:** uniqueness, "exactly one current revision" and similar rules are unique or partial unique indexes. References are foreign keys.
3. **Across objects, and transitions:** rules that span several objects (for example "a minor's testimony publishes no display name", which joins the consent record) and the permitted testimony transitions (section 2.3.2) are enforced in the domain layer, not by triggers. Triggers would duplicate the domain logic in a second language for little extra safety.
4. Every constraint, at every level, has a test that tries to create the invalid state and expects a failure.

#### 1.4.1 State and field presence

Name an object's lifecycle field `state`. Where field presence varies by state, list affected fields down the left and possible states across the top. A state may have separate columns for cases that depend on its history without introducing new state values. Fields omitted from the matrix follow their declared types in every state.

- **Required:** the field must have a value.
- **Optional:** the field may have a value or be absent. If the cell names a condition, the field is absent unless that condition holds.
- **Absent:** the field must have no value.

The matrix is the sole definition of state-dependent presence for that object. Do not restate its cells as separate boolean constraints. Keep other rules, such as uniqueness, value comparisons, and cross-object rules, outside the matrix. A matrix describes valid snapshots, not allowed transitions; check the transition rules separately to ensure that every permitted transition yields a valid snapshot.

### 1.5 Named enumerations

Descriptive vocabularies, the ones contributors choose from to describe themselves or their testimony, are named enumerations: defined once here, with stable codes and proposed English labels, and referred to by name (owner decision, 2026-11-19). Labels are reviewed and translated in the frontend work (#27); codes do not change once published. Lifecycle values such as states and statuses stay inline `enum(...)` lists on their objects.

Rule for open vocabularies: a vocabulary that describes the world cannot be complete, so it ends with `other`. The field using it has a companion `<field>_note` of type `line(200)?`, an optional free-text comment, independent of the value chosen: a contributor may choose `other` without a note, or any value with one. Vocabularies that are closed by definition (a numeric scale, or categories defined by the constitution) have no `other`, and say why.

| Enumeration | Codes and proposed labels | Open | Used by |
| --- | --- | --- | --- |
| `IdentityMode` | `named` "Under my name"; `pseudonymous` "Under a pseudonym"; `anonymous` "Anonymously" | No: exhaustive by definition | `identity_mode` (2.4) |
| `AgeRange` | `18-24`, `25-34`, `35-44`, `45-54`, `55-64`, `65-74`, `75-plus` "75 and over" | No: a partition of ages (section 2.4.1) | `age_range` (2.4) |
| `OrganizationType` | `none` "No organization"; `self-employed` "Self-employed"; `company` "Company"; `public-sector` "Public sector"; `education` "Education or research"; `non-profit` "Non-profit"; `other` "Other" | Yes | `organization_type` (2.4) |
| `RelationshipToAI` | `user` "I use AI"; `non-user` "I don't use AI"; `refuser` "I refuse to use AI"; `builder` "I build AI"; `researcher` "I study AI"; `affected-by` "I am affected by AI"; `unsure` "Unsure"; `other` "Other" | Yes | `relationship_to_ai` (2.4) |
| `ActivityDomain` | See section 1.5.1 | Yes | `activity_domain` (2.4) |
| `AIUseFrequency` | `never` "Never"; `rarely` "Rarely"; `monthly` "About monthly"; `weekly` "About weekly"; `daily` "Daily"; `constantly` "Constantly"; `unsure` "Unsure" | No: an ordered scale, with `unsure` for the rest | `ai_use_frequency` (2.7) |
| `Attitude` | `enthusiastic` "Enthusiastic"; `positive` "Positive"; `mixed` "Mixed"; `indifferent` "Indifferent"; `negative` "Negative"; `hostile` "Hostile"; `unsure` "Unsure"; `other` "Other" | Yes | `attitude` (2.7) |
| `AIUse` | `research-ideation`, `structuring`, `drafting`, `translation`, `editing-proofreading`, `other`, with the labels of the [authorship disclosure specification](authorship-disclosure.md) | Yes: the contributor may report multiple kinds of use | `uses` (2.6) |
| `TranslationProducer` | `contributor` "The contributor"; `project-human` "A person, for the project"; `machine` "Machine translation" | No: exhaustive by definition | `producer_kind` (2.9) |

#### 1.5.1 Activity domains

A broad, self-described category for the contributor's principal activity, whether paid or unpaid. It describes what the contributor does, not their employer's industry, employment status or the testimony's topic. Preserve these stable codes and definitions in the edition's schema documentation. New codes must not change the meaning of existing ones.

| Code | English label | Meaning |
| --- | --- | --- |
| `education` | Education and learning | Teaching, training, studying or supporting people who learn. |
| `health-care` | Health and care | Providing health services or caring for people, including unpaid caregiving. |
| `science` | Natural and social sciences | Studying the natural world or human societies through scientific inquiry. |
| `technology` | Computing and technology | Developing or operating software, computing systems or digital services. |
| `engineering` | Engineering and manufacturing | Designing or making physical products, equipment and production systems. |
| `construction` | Construction and maintenance | Building, repairing or maintaining buildings and other physical structures. |
| `agriculture-environment` | Agriculture, food production and the environment | Growing or raising food, managing land or caring for the natural environment. |
| `transport-infrastructure` | Transport, energy and infrastructure | Moving people or goods, providing energy or operating essential infrastructure. |
| `arts-media` | Arts, culture and media | Creating, producing or sharing artistic, cultural or journalistic work. |
| `commerce-services` | Trade, hospitality and customer services | Selling goods or providing hospitality and other customer-facing services. |
| `business-finance` | Business, finance and administration | Managing organizations or carrying out financial or administrative work. |
| `law-public-service` | Law, government and public service | Practising law, working in government or delivering public services. |
| `community` | Community and social services | Organizing community activity or providing social support. |
| `other` | Other | The activity does not fit a listed category. |

## 2. Objects

### 2.1 Account (`private`)

The private identity behind contributions ([privacy assumptions](../constitution/privacy-assumptions.md) 2 and 3).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `internal_id` | `unique id` | private | Never exposed |
| `email` | `unique email` | private | The only contact and withdrawal channel |
| `email_verified_at` | `instant?` | private | Set by the first successful magic-link sign-in |
| `created_at` | `instant` | private | |
| `last_sign_in_at` | `instant?` | private | |
| `interface_locale` | `enum(en, fr)` | private | For emails; more locales later |
| `state` | `enum(active, restricted, closed)` | operational | |
| `restriction_reason` | `line(200)?` | operational | Publishing rule cited (moderation principles, "Practice" 1) |
| `closed_at` | `instant?` | private | Starts the retention clock (section 6) |

| Field | Active | Restricted | Closed |
| --- | --- | --- | --- |
| `restriction_reason` | Absent | Required | Absent |
| `closed_at` | Absent | Absent | Required |

Constraint: `email_verified_at`, `last_sign_in_at` and `closed_at`, when present, are not earlier than `created_at`.

No names, photos, phone numbers, postal addresses or identity-provider data are collected.

### 2.2 Sign-in token (`operational`, short-lived)

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `token_hash` | `unique hash` | operational | Hash of a single-use random token. The token itself is never stored. |
| `email` | `email` | operational | The address it was sent to |
| `created_at` | `instant` | operational | |
| `expires_at` | `instant` | operational | 15 minutes after creation (threat model, section 3.1) |
| `used_at` | `instant?` | operational | |

Constraints: `expires_at > created_at`; `used_at`, when present, lies between `created_at` and `expires_at`.

Deleted once used or expired, after at most 24 hours.

### 2.3 Testimony

The primary object. **One testimony per account** (owner decision, 2026-11-19). A contributor who has more to say edits their testimony (section 2.5) rather than adding another, so the guestbook does not turn into a blogging platform, and the number of testimonies tracks the number of people who took part. Signing in with another address remains possible, so the count is an indicator, not a proof.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `internal_id` | `unique id` | private | Assigned at draft creation; stable for the object's whole life ([identifiers](identifiers.md), section 1) |
| `public_id` | `unique public_id?` | public | Assigned at first publication; never reused ([identifiers](identifiers.md), section 1.1) |
| `account` | `unique ref(Account)?` | private | Never public, never exported |
| `state` | `enum(draft, submitted, published, awaiting-edit, withdrawn)` | operational | See section 2.3.2 |
| `active_legal_hold` | `ref(ModerationRecord)?` | operational | Points to the moderation record that opened the current hold (section 2.3.3) |
| `public_revision` | `ref(Revision)?` | public | The revision shown when public access is permitted (sections 2.5 and 3) |
| `archived_revision` | `ref(Revision)?` | public | The last approved revision, which editions export (section 2.5, rule 8) |
| `language` | `lang?` | public | Of the original text, declared by the contributor. |
| `body` | derived | public | The body of `public_revision`; not stored on the testimony |
| `received_at` | `instant?` | private | First submission. Decides the edition period (section 5). |
| `published_at` | `instant?` | public as a date | First publication. Published and exported as its UTC date only, to limit correlation with events (threat model, section 3.3). |
| `withdrawn_at` | `instant?` | private | Kept privately to schedule privacy revisions and prune the erase-on-restore list. Never public. |
| `edition_period` | `year?` | public | The cutoff year of the period the testimony belongs to (section 5) |
| `licence` | `enum(CC-BY-4.0)?` | public | Stored per testimony so a future change does not rewrite history (ADR 0009) |
| `withdrawal_code_hash` | `hash?` | private | Keyed hash of the withdrawal code issued when the account is closed and the testimony kept ([deletion lifecycle](deletion-lifecycle.md), section 1) |
| `closed_account_email_hmac` | `hash?` | private | Keyed HMAC of the former account email, to verify control of that mailbox; never reversible into the address (section 2.16) |

Attribution is not a stored string. It is derived from the public identity (section 2.4): `identity_mode` and, for named and pseudonymous testimonies, `display_name`. An anonymous testimony has no attribution value at all, and interfaces and citations render it with the localized label "Anonymous" or "Anonyme". A pseudonymous contributor who calls themselves "Anonymous" therefore stays distinguishable from an anonymous testimony in the data. The rendered attribution string of ADR 0009 is produced from these fields at display and export time.

| Field | Draft | Submitted | Published | Awaiting edit | Withdrawn |
| --- | --- | --- | --- | --- | --- |
| `public_id` | Absent | Absent | Required | Required | Required |
| `account` | Required | Required | Optional | Optional | Absent |
| `active_legal_hold` | Absent | Optional | Optional | Optional | Absent |
| `public_revision` | Absent | Absent | Required | Absent | Absent |
| `archived_revision` | Absent | Absent | Required | Required | Absent |
| `language` | Optional | Required | Required | Required | Absent |
| `received_at`, `edition_period` | Absent | Required | Required | Required | Absent |
| `published_at` | Absent | Absent | Required | Required | Absent |
| `withdrawn_at` | Absent | Absent | Absent | Absent | Required |
| `licence` | Required | Required | Required | Required | Absent |
| `withdrawal_code_hash`, `closed_account_email_hmac` | Absent | Absent | Optional if unlinked | Optional if unlinked | Absent |

"Unlinked" means the testimony is no longer linked to an account.

Constraint: when present, `edition_period` equals the UTC year of `received_at` (section 5).

#### 2.3.1 Text format

The body is CommonMark 0.31.2 source text, of type `markdown(50000)` (owner decision, 2026-11-19). The maximum of 50,000 characters stops abuse without constraining a long essay, and is reviewed if real testimonies approach it. The body is trimmed and has at least one non-whitespace character.

1. Only CommonMark is accepted, with no extensions (no tables, footnotes or task lists).
2. Raw HTML is never rendered: the renderer runs with HTML disabled, so any HTML in the source shows as literal text.
3. Images are never rendered. Image syntax is shown as its alternative text, or as a plain link.
4. Links are rendered only for `https` and `http` URLs, with `rel="ugc nofollow noopener"`. Any other scheme is shown as text.
5. Rendering uses a maintained CommonMark library, for example markdown-it-py (4.3.0 on PyPI on 2026-11-19), and the HTML output is passed through an allow-list sanitizer, for example nh3 (0.3.8), as a second barrier. The Content-Security-Policy of the threat model still applies.
6. The editor offers "Write" and "Preview" tabs. Editing opens on "Write"; reading a testimony shows the rendered text. The rendered form looks like the markup, which keeps the interpretability burden close to plain text's.
7. The search vector is built from the rendered text, not from the markup.
8. Headings are rebased when rendered, so that a testimony never repeats the page's `h1`. A heading of level `n` in the source is rendered at level `n + b`, where `b` is the base level configured for the context (for example the testimony page, a listing or an edition's HTML). A level above 6 is rendered as a `div` with `role="heading"` and `aria-level` set to the computed level. The source text is not changed. Styling is decided in the frontend phase.

In editions, the source text is the canonical body. It is valid UTF-8 plain text and readable as such; the HTML rendering is derived (archive format, section 3).

#### 2.3.2 State transitions

Review applies to revisions (section 2.5). Returning an edit does not change the testimony's state when the previous public version is still safe.

```mermaid
stateDiagram-v2
    state "Awaiting edit" as awaiting_edit
    [*] --> draft: create
    draft --> [*]: discard or expire
    draft --> submitted: submit
    submitted --> submitted: edit or return
    submitted --> published: first approval
    submitted --> [*]: expire after return or remove under protocol
    published --> published: edit, approval or return to safe version
    published --> awaiting_edit: hide for ordinary moderation
    published --> withdrawn: withdrawal or removal
    awaiting_edit --> awaiting_edit: edit or return correction
    awaiting_edit --> published: approve correction or clear mistaken hiding
    awaiting_edit --> withdrawn: withdrawal or removal
    withdrawn --> [*]
```

| From | To | Who | Effect |
| --- | --- | --- | --- |
| none | `draft` | contributor | Assign `internal_id`. |
| `draft` | `submitted` | contributor | Write consent and record language, receipt time and edition period. The first revision is pending. |
| `submitted` | `submitted` | contributor or moderator | An edit adds a pending revision; a return leaves the testimony unpublished. |
| `submitted` | `published` | moderator | Approve a revision, assign `public_id` and `published_at`, and update search and static renderings. |
| `published` | `published` | contributor or moderator | An edit goes live as a pending revision where permitted; approval confirms it; a return restores the previous version if it is safe (section 2.5). |
| `published` | `awaiting-edit` | moderator | Hide the testimony for an ordinary correction or pending impersonation review. Clear the public revision pointer and retain the archived revision, public ID and original publication time. |
| `awaiting-edit` | `awaiting-edit` | contributor or moderator | The contributor submits a correction, or the moderator returns it for another edit. Nothing becomes public. |
| `awaiting-edit` | `published` | moderator | Approve a correction, or explicitly restore the approved version if it was hidden in error and no correction remains necessary. Keep the public ID and original publication time. |
| `published` or `awaiting-edit` | `withdrawn` | contributor or moderator | On verified withdrawal or a removal decision, run the deletion lifecycle and leave a tombstone. |
| `draft` | deleted | contributor or system | Discard or expire an abandoned draft. No public ID ever existed. |
| `submitted` | deleted | system | Only if the latest revision was returned and the contributor did not edit it within the [retention period](retention.md). |
| `submitted` | deleted | moderator | Remove a never-published testimony only when authorized under the illegal-content protocol. No public ID is assigned. |

#### 2.3.3 Active legal hold (operational)

A testimony is quarantined when its `active_legal_hold` field is present. Quarantine is an access restriction under the [illegal-content protocol](../operations/illegal-content.md), not a lifecycle state or a separate object. Each testimony has zero or one active hold and may have many moderation records over time. The active reference must point to a `quarantine` decision whose existing `testimony` reference points back to the same testimony.

1. A moderator may open a hold on a `submitted`, `published` or `awaiting-edit` testimony. The system may open one only under the [automatic hiding rules](reports.md#3-what-a-report-triggers). Starting an additional notice review does not create a second hold or replace the first record.
2. Opening the hold writes the moderation record and sets the reference together. It keeps the lifecycle state, publication identity, revision pointers and revision contents intact. It blocks public and contributor access to the content and ordinary edits, reviews and expiry. The moderation interface shows metadata by default; access to the text follows the illegal-content protocol. Known project-controlled caches and static renderings are invalidated as part of hiding.
3. An authorized release clears the reference, not the opening moderation record, without itself changing state or revisions. An unfounded report therefore does not turn a submission into a publication or expose a testimony already awaiting an edit. If a correction or removal is required, apply the authorized outcome before release or atomically with it, so there is no window in which the unsafe version is public. Only the protocol may authorize disposal during a hold: leave a tombstone if previously published, otherwise delete without assigning a public ID.
4. Keep the opening moderation record while it is referenced by an active hold. Record the disposition under the moderation and evidence retention rules.

### 2.4 Public identity (all optional)

Every field is optional and published only if the contributor fills it in. Because there is one testimony per account, the identity is in effect the account's public identity, but it is stored with the testimony and never linked publicly to the account. A contributor can change any field by editing; changes to identity fields follow section 2.5 like text changes.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `identity_mode` | `enum(IdentityMode)` | public | |
| `display_name` | `line(100)?` | public | For `named` and `pseudonymous` only |
| `age_range` | `enum(AgeRange)?` | public, with rules | Section 2.4.1 |
| `country` | `country?` | public | |
| `region` | `line(100)?` | public | Shown on the testimony page as given; not a filter ([browsing and filters](browsing-and-filters.md), section 3.1) |
| `languages` | `list(lang)?` | public | The languages the contributor lives in, distinct from the testimony's language. No duplicates. |
| `profession` | `line(100)?` | public | |
| `activity_domain` | `enum(ActivityDomain)?` | public | Optional single choice for browsing, independent of the free-text `profession` |
| `activity_domain_note` | `line(200)?` | public | Section 1.5 |
| `organization` | `line(200)?` | public | |
| `organization_type` | `enum(OrganizationType)?` | public | |
| `organization_type_note` | `line(200)?` | public | Section 1.5 |
| `relationship_to_ai` | `set(enum(RelationshipToAI))?` | public | Must not invite sensitive disclosure (legal research, section 3) |
| `relationship_to_ai_note` | `line(200)?` | public | Section 1.5 |
| `link` | `url?` | public | Rendered `rel="ugc nofollow noopener"` (ADR 0003) |

Constraints:

1. `(identity_mode = 'anonymous') = (display_name IS NULL)`.
2. Domain layer, because it joins the consent record: a testimony whose consent record has `declared_age_band = 'under-16'` has `identity_mode` `anonymous` or `pseudonymous`, and no `age_range`, `link`, `organization`, `organization_type`, `organization_type_note` or `region` (ADR 0013, D5). A display name that looks like a real name is a moderator check, not a constraint.

The contribution form shows this guidance beside the activity domain selector: "Choose the category that most specifically describes your principal activity. For example, if you are a software engineer, choose Computing and technology rather than Engineering and manufacturing." A blank selection means the contributor has not provided a category; it is distinct from Other.

#### 2.4.1 Age ranges

Public values: `18-24`, `25-34`, `35-44`, `45-54`, `55-64`, `65-74`, `75-plus`. A minor's testimony shows no age and no age range at all. An "under-18" label would itself mark the contributor as a minor, which makes them a target ([privacy research](../research/privacy-failures.md), R17.2; legal research, section 4). A minor who wants to say they are young can say so in the text. The declared age band used for consent (section 2.8) is a separate field, and is never derived from or into the public value.

### 2.5 Revisions, review and the public timeline

A testimony can be edited freely, anywhere in the text: a typo, a sentence in the middle, or a new chapter (owner decision, 2026-11-19). Edits are not limited to addenda. Every edit is just an edit: there is no separate "request changes" step. The revision, which holds the content, is the unit of review (owner decision, 2026-11-19). The public history stays visible as a timeline of dated revisions, but superseded text is not kept once it has been reviewed, so that a contributor can genuinely remove something, such as personal data added by mistake.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)` | operational | |
| `sequence` | `pos` | operational | Order of saving, per testimony |
| `revision_number` | `pos?` | public | Assigned when the revision first becomes public, in order; never reused, because citations name it (identifiers, section 6) |
| `state` | `enum(pending, approved, returned)` | operational | Review state, independent of the testimony state |
| `body` | `markdown(50000)?` | public while shown, private otherwise | Kept only while needed (rule 7) |
| `summary` | `line(200)?` | public | Optional "what changed" line written by the contributor |
| `submitted_at` | `instant` | private | |
| `live_at` | `instant?` | public as a date | When the revision became public, if it did |
| `reviewed_at` | `instant?` | operational | |
| `review_record` | `ref(ModerationRecord)?` | operational | For a returned revision: the record with rule, reason and guidance |

| Field | Pending | Approved | Returned |
| --- | --- | --- | --- |
| `reviewed_at` | Absent | Required | Required |
| `review_record` | Optional | Optional | Required |

Constraints:

1. `(testimony, sequence)` and `(testimony, revision_number)` are unique.
2. `(revision_number IS NULL) = (live_at IS NULL)`.
3. Domain layer: the testimony's `public_revision` and `archived_revision` have a body, and `archived_revision` is `approved`.

Rules:

1. **What is reviewed.** A testimony's pending revisions, those saved since its last reviewed revision, are reviewed together, and the moderator decides on the latest. "Submit, then fix a typo a minute later" is one review. The review interface shows the pending revisions as a timeline with exact times, with the whole diff from the last approved revision to the latest and the diff between any two consecutive revisions. Diffs highlight individual changed words, not only lines, in the manner of an editor's side-by-side diff view (exact design in the frontend phase); Python's standard `difflib` computes them.
2. **Approving** marks the pending revisions `approved`. The latest becomes both `public_revision` and `archived_revision`. On first approval the testimony becomes `published` and gets its `public_id`; each revision that becomes public gets the next `revision_number`.
3. **Edits to a published testimony go live at once,** as pending revisions shown publicly, and are reviewed afterwards (owner decision, 2026-11-19). Reports are the safety net, and under the DSA a host acts once it knows (illegal-content protocol, section 2). Exception: edits to the testimony of a contributor under 16 stay private until approved, because the publication restrictions need a moderator. There is no edit size limit.
4. **`public_revision`** is the latest live revision that has not been returned. **`archived_revision`** is the latest approved revision. They differ only while live edits await review.
5. **Returning** marks the pending revisions `returned`, with the rule, the reason and guidance on what to change, sent to the contributor in one email. The latest returned text stays available to the contributor, who edits it; the edit is a new pending revision. Returned revisions are never public. Returning is an ordinary outcome, and its wording must not suggest a sanction: most returns are about accidents made in good faith, such as a colleague's name or a phone number.
6. **Returning on a published testimony** leaves the moderator two options:
   1. keep the previous version: `public_revision` goes back to `archived_revision`, and the testimony stays published. The returned revisions leave the public timeline, and their numbers are not reused;
   2. hide for correction: when the previously approved text itself must not stay public, for example because it contains personal data reported after approval, move the testimony to `awaiting-edit`. It stays hidden until the contributor's edit is approved or the testimony is withdrawn. If no edit comes, it stays hidden indefinitely (owner decision, 2026-11-19).
7. **Bodies kept.** A revision keeps its body while it is the `public_revision`, the `archived_revision`, pending, or the latest returned revision of its testimony. Its body is deleted as soon as it is none of these, so reviewed and superseded text does not accumulate. An active legal hold suspends ordinary deletion under section 2.3.3.
8. **Editions export `archived_revision` only for testimonies eligible for public access** (section 3), never unreviewed text. An edition keeps the revision it captured; a contributor who wants text removed from hosted editions asks for it, and a privacy revision follows (deletion lifecycle, section 1).
9. **There is no moderator redaction.** The moderator never changes a contributor's text, so the public record never carries a "redacted" mark.
10. **The public page** shows a short timeline, folded by default: one line per day, with the date and the summaries of that day's public revisions, ordered by `live_at`.
11. Identity and structured fields are edited with the same flow and appear in the timeline as "details updated", without their old values.

### 2.6 Authorship disclosure (`public`)

`AuthorshipDisclosure` is the structured value defined in the [authorship and AI-use disclosure specification](authorship-disclosure.md).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `uses` | `set(enum(AIUse))` | public | Optional; absent means no AI use declared |
| `partial` | `bool?` | public | Required when `uses` is present; true means the declared uses apply only to specific parts |
| `other_note` | `line(200)?` | public | Available only when `uses` contains `other` |
| `provider` | `line(100)?` | public | For example OpenAI, Anthropic |
| `product` | `line(100)?` | public | For example ChatGPT, Claude Code |
| `model` | `line(100)?` | public | For example GPT, Claude |
| `model_version` | `line(100)?` | public | Version, or a representative date where there is none |
| `mode_or_setting` | `line(200)?` | public | For example effort level, temperature |
| `inputs` | `markdown(1000)?` | public | What information the AI system received or had access to |
| `workflow` | `markdown(1000)?` | public | Prompts or workflow description |
| `changes_after` | `markdown(1000)?` | public | What the person changed afterwards |
| `comment` | `markdown(1000)?` | public | |

Constraint: when `uses` is absent, `partial` and every detail field are absent. When `uses` is present, `partial` is required. `other_note` requires `other` in `uses`. All fields are defined in the authorship disclosure specification.

### 2.7 Structured testimony fields (`public`, optional)

A deliberately short set, to keep the form from feeling like a survey (editorial principles, "Testimonies" 3). The free text remains the testimony.

| Field | Type |
| --- | --- |
| `ai_use_frequency` | `enum(AIUseFrequency)?` |
| `tools_used` | `list(line(100))?` |
| `attitude` | `enum(Attitude)?`, self-described |
| `attitude_note` | `line(200)?` (section 1.5) |
| `prediction` | `text(2000)?`, free text "to leave on record" |
| `prediction_horizon` | `year?` |

Constraint: `prediction_horizon IS NOT NULL` implies `prediction IS NOT NULL`.

Controlled values are the named enumerations of section 1.5.

### 2.8 Consent and age record (`evidence`)

Kept to show that publication was lawful (legal research, sections 2 to 4). One record per submission, and per correction.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)` | evidence | |
| `publication_consent_at` | `instant` | evidence | The single publication statement, which is also the explicit consent to sensitive self-disclosure under GDPR art. 9(2)(a) (ADR 0013, D6). One field, so the two consents cannot diverge. |
| `licence_grant_version` | `line(20)` | evidence | Version of the CC BY 4.0 plus project-grant text accepted (ADR 0009) |
| `terms_version`, `privacy_notice_version` | `line(20)` | evidence | Versions shown at submission |
| `consent_locale` | `enum(en, fr)` | evidence | Language of the texts shown |
| `declared_age_band` | `enum(under-16, 16-or-over)` | evidence | Single threshold (ADR 0013, D4). Not the exact age. |
| `consent_path` | `enum(self, parental)` | evidence | |
| `parental_consent_at` | `instant?` | evidence | Parental path only |
| `parental_method` | `enum(email-link)?` | evidence | Parental path only. Verification data itself, such as the parent's email, is deleted once verification completes (CNIL Recommendation 7, legal research section 4). |

Constraints:

1. `(consent_path = 'parental') = (declared_age_band = 'under-16')`.
2. `parental_consent_at IS NOT NULL` implies `consent_path = 'parental'`, and `(parental_consent_at IS NULL) = (parental_method IS NULL)`.
3. Domain layer: a testimony on the parental path cannot be published before `parental_consent_at` is set.

The parental flow and its threshold are decided in [ADR 0013](../decisions/0013-legal-bases-and-minors.md) (#12, #17).

### 2.9 Translation (`public` once published)

As required by the [multilingual principles](../constitution/multilingual-principles.md).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)` | operational | |
| `translation_id` | `line(16)`, lowercase letters and digits | public | Several translations per language are allowed, for example machine and human. |
| `language` | `lang` | public | Differs from the testimony's language |
| `body` | `text(100000)` | public | |
| `source_revision` | `pos` | public | Which revision was translated. A translation of an older revision is flagged as possibly outdated. |
| `producer_kind` | `enum(TranslationProducer)` | public | |
| `producer_name` | `line(200)` | public | For machines: system name and version. For people: as they wish to be credited, or "the project". |
| `created_at` | `instant` | public as a date | |
| `reviewed_at` | `instant?` | public as a date | Present if a person reviewed it. Editions also carry a derived `reviewed` boolean for readability. |
| `state` | `enum(draft, published, retracted)` | operational | |

Constraints: `(testimony, translation_id)` is unique; `reviewed_at`, when present, is not earlier than `created_at`.

Field presence does not vary by translation state.

Only published testimonies may be machine-translated, and only through an EU processor under a DPA or a self-hosted system (threat model, section 3.6).

### 2.10 Moderation record (`operational`)

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)?` | operational | Cleared at withdrawal unless a legal hold applies (deletion lifecycle, section 3) |
| `revision` | `ref(Revision)?` | operational | The latest revision of the review decided (section 2.5, rule 1) |
| `decision` | `enum(approve, return, return-and-hide, remove, quarantine, restrict-account)` | operational | `return` keeps a safe previous version public; `return-and-hide` moves the testimony to `awaiting-edit`; `quarantine` starts a legal hold |
| `guidance` | `text(2000)?` | operational | For returns: what to change, written for the contributor and sent with the statement of reasons |
| `rule` | `line(50)?` | operational | Identifier of the publishing rule applied (moderation principles, "Practice" 1) |
| `note` | `text(5000)?` | operational | Private moderator note. Must not copy the offending content (#41). |
| `decided_by` | `line(100)` | operational | |
| `decided_at` | `instant` | operational | |
| `statement_sent_at` | `instant?` | operational | Statement of reasons to the contributor (DSA art. 17, legal research section 5) |

Constraints: `decision IN ('return', 'return-and-hide', 'remove', 'restrict-account')` implies `rule IS NOT NULL`; `decision IN ('return', 'return-and-hide')` implies `guidance IS NOT NULL`.

### 2.11 Notice (`operational`)

A third-party notice about published content (DSA art. 16, LCEN; #41).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `received_at` | `instant` | operational | |
| `channel` | `enum(form, email, post, authority)` | operational | |
| `reason` | `enum(csam, threat, doxxing, about-me, impersonation, secrets, defamation, other-illegal, harassment, spam, other)` | operational | The reason chosen on the form ([reports](reports.md), section 1) |
| `priority` | `enum(urgent, high, normal, low)` | operational | Derived from the reason, lowered for repeatedly unfounded reporters |
| `confirmed_at` | `instant?` | operational | When the reporter confirmed their email; absent for anonymous reports of child sexual abuse material |
| `auto_hidden` | `bool` | operational | Whether this notice triggered the capped automatic hiding ([reports](reports.md), section 3, item 4) |
| `testimony_public_id` | `public_id` | operational | |
| `notifier_contact` | `text(1000)?` | operational | Only what the notifier gives and the procedure needs |
| `grounds` | `text(5000)` | operational | |
| `outcome` | `enum(no-action, returned, removed, quarantined, referred)?` | operational | |
| `outcome_at` | `instant?` | operational | |

Constraint: `(outcome IS NULL) = (outcome_at IS NULL)`.

### 2.12 Withdrawal request (`operational`, then minimal `evidence`)

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `scope` | `enum(testimony, field, earlier-text, account)` | operational | The testimony; one public-identity field; superseded text still present in hosted editions (section 2.5, rule 8); or the testimony and the account |
| `field_name` | `enum(display_name, age_range, country, region, languages, profession, activity_domain, activity_domain_note, organization, organization_type, organization_type_note, relationship_to_ai, relationship_to_ai_note, link)?` | operational | For `scope = 'field'` only |
| `testimony` | `ref(Testimony)?` | operational | Cleared when the request completes |
| `requested_at` | `instant` | operational | |
| `verified_at` | `instant?` | operational | Verification by magic link to the account email |
| `steps` | `list(enum(...))` | operational | Propagation checklist ([deletion lifecycle](deletion-lifecycle.md), section 3) |
| `public_id` | `public_id?` | evidence | Kept after completion, with no account link (legal research, section 10) |
| `completed_at` | `instant?` | evidence | |
| `minor_at_collection` | `bool` | evidence | Whether the accelerated erasure right for data collected from minors applied (Loi I&L art. 51 II) |

Constraints:

1. `(scope = 'field') = (field_name IS NOT NULL)`.
2. `requested_at <= verified_at <= completed_at`, where present.
3. `completed_at IS NOT NULL` implies `testimony IS NULL`.

### 2.13 Tombstone (`public`)

What remains publicly of a withdrawn or removed testimony: its `public_id` and the fact that it was withdrawn. It is not a separate object: the testimony row is reduced to the Withdrawn column of section 2.3, including its internal key and private `withdrawn_at` for deletion operations.

Nothing else is shown or exported: no text, identity, language, country, edition labels, cause or date. Contributor withdrawal and moderation removal look the same publicly, so a tombstone never says "removed for illegal content". The cause stays in the operational records for as long as they are retained. The withdrawal date is not shown either, even coarsened to the month, because no reader or mirror needs it and each published detail narrows who withdrew and when (owner decision, 2026-11-19).

### 2.14 Context document and reference record (`public`, project-authored)

#### 2.14.1 Context document

Defined by plan section 16 and [ADR 0019](../decisions/0019-context-pages.md). Each language version is a separate document linked by `slug`.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `slug` | `line(100)` | public | [Identifiers](identifiers.md), section 5 |
| `language` | `lang` | public | Language of this version |
| `title` | `line(200)` | public | |
| `body` | `markdown` | public | Source in the repository |
| `published_on` | `date` | public | First publication |
| `updated_on` | `date?` | public | Last revision |
| `reviewed_on` | `date?` | public | Last review, even if no changes were needed |
| `sources` | `list(text(1000))` | public | Full bibliography entries in citation-number order |
| `authorship` | `AuthorshipDisclosure?` | public | The owner's [AI-use disclosure](#26-authorship-disclosure-public), shown with the page and preserved in the edition when present |

Constraint: `(slug, language)` is unique.

#### 2.14.2 Reference record

Defined by plan section 18 and [ADR 0020](../decisions/0020-reference-shelf.md).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `slug` | `unique line` | public | [Identifiers](identifiers.md), section 5 |
| `name` | `line` | public | Resource name |
| `role` | `line` | public | What the resource is for |
| `category` | `line` | public | Grouping label |
| `operator` | `line` | public | Responsible person or organization |
| `homepage` | `url` | public | |
| `resource_url` | `url?` | public | Address of the specific resource |
| `description` | `text` | public | What the resource contains |
| `languages` | `list(lang)?` | public | Known languages of the external work |
| `verified_on` | `date` | public | Last successful verification |
| `last_known_status` | `text` | public | Availability and any caveats |
| `licence` | `text` | public | Resource licence or "not stated" |
| `licence_source` | `url?` | public | Source for the licence information |
| `snapshot_eligible` | `enum(yes, no, unknown)` | public | Whether a copy may be distributed under the edition's licence |
| `local_snapshot` | `LocalSnapshot?` | public | Optional even when eligible; present only when a snapshot is included |
| `notes` | `text` | public | Additional caveats or notes |

`LocalSnapshot` is a structured value:

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `path` | `line` | public | Path within the edition |
| `checksum` | `hash` | public | Digest of the snapshot |

`languages` describes the external work, not the language of the shelf interface or description. List known available languages as distinct BCP 47 tags; omit the field if none are known. Language does not restrict inclusion.

The reference shelf is a shared Further Reading section for context pages. Multiple pages can point readers to the same record, which explains what they can find in the external resource. Each context page's bibliography remains separate: it identifies the sources that support specific claims on that page.

Both are project material, licensed CC BY 4.0 ([ADR 0016](../decisions/0016-project-licensing.md)).

### 2.15 Edition (`public`)

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `edition_id` | `unique line(30)`, pattern `<cutoff-year>.<revision>` or `<year>-rehearsal.<n>` | public | [Identifiers](identifiers.md), section 4 |
| `cutoff` | `date` | public | Last `received_at` date included |
| `built_at` | `instant` | public as a date | |
| `supersedes` | `line(30)?` | public | The previous revision, if any |
| `state` | `enum(rehearsal, current, superseded)` | public | |
| `manifest_digest` | `hash` | public | Defined by the archive format (#13) |
| `signature` | `text(10000)?` | public | Defined by the archive format (#13) |

Constraint: the UTC date of `built_at` is later than `cutoff`.

Field presence does not vary by edition state.

### 2.16 Operational records

- **Rate-limit counters:** keyed by account or by a keyed hash of the IP address, with a salt rotated at least daily, so stored keys cannot be reversed into addresses. Retention is the counting window only, at most 24 hours.
- **Derived identifiers:** any value derived from an email or IP address is a keyed HMAC, whose key is held outside the database, never a plain hash. An unkeyed hash of a small input space can be reversed ([privacy research](../research/privacy-failures.md), R14.3).
- **No uploads:** the MVP accepts text only, so there are no images or documents whose metadata (EXIF, GPS, document properties) could identify the contributor. If uploads are ever added, that metadata must be stripped and files re-encoded at intake (R14.4).
- **Admin audit log:** actor, action, object reference and time, append-only (threat model, section 3.2). Never contains testimony text or emails.
- **Sessions:** framework-managed, server-side and revocable.

## 3. Testimony visibility and lifecycle rules

Invariants for the [state transitions](#232-state-transitions):

1. A testimony has a `public_id` if and only if it has been published at least once.
2. **Public access rule:** testimony content is eligible only when its `state` is `published` and no active legal hold exists. Apply this same rule to public pages, data endpoints, translations, indexes, search, caches, static renderings and selection for new editions. Ineligible testimonies answer the same 404 at their URLs, except `withdrawn`, which answers 410 with the permanent tombstone ([identifiers](identifiers.md), section 3).
3. No path leads from `withdrawn` back to `published`. A contributor who changes their mind submits a new testimony, which gets a new `public_id`; the withdrawn one no longer counts against the one-testimony rule because its account link is cleared.
4. A withdrawal request on a testimony under legal hold is recorded and answered within the deadline, but executed only once the hold ends. Without a hold, withdrawal proceeds normally, including in `awaiting-edit`. Process a pending verified withdrawal before allowing public access again. Erasure can be limited where the data is needed for legal claims or a legal obligation (GDPR art. 17(3); to be confirmed in #41's open items).
5. The consent record of the submission that led to publication is kept while the testimony is published.

## 4. Relationships and linkability

- Account to testimony is private, and one-to-one (section 2.3). No public page, export, URL or identifier reveals the account.
- Public IDs are random and assigned at publication, so publication order does not reveal account grouping.
- Moderators see the account link only where needed: restriction and withdrawal verification.

## 5. Edition periods

Accepted by the owner (2026-11-19).

1. A testimony belongs to the period of its `received_at` instant: the period whose cutoff is the next 31 December, in UTC. This follows plan section 19, where a submission received after the cutoff "becomes part of a subsequent archival period".
2. An edition cannot be built while any testimony of its period has a pending revision: the build refuses to start and lists them. The moderation queue therefore separates pending reviews of testimonies received up to the cutoff from those received after it, and shows the first group first, so that the edition's backlog is visible and cleared with priority. The edition is then built, for example in the following January.
3. The edition period is public, because readers and researchers need to know which time capsule a testimony belongs to. It reveals no more than the publication date already does.

## 6. Retention

Retention periods are specified in the [retention schedule](retention.md). This model fixes what each period starts from:

| Object | Clock starts at |
| --- | --- |
| Abandoned draft | Last edit |
| Submitted testimony never published, whose latest revision was returned | Return, if the contributor does not edit it |
| Moderation records | Decision |
| Sign-in tokens | Creation |
| Rate-limit counters | Window start |
| Account | Closure |
| Consent record | Withdrawal or deletion of the testimony |
| Withdrawal evidence | Completion |

## 7. Search

Full-text search uses PostgreSQL per-language configurations: `french` and `english` for those languages, and `simple` for languages without a stemmer (ADR 0010). The search vector is derived from the current public version and updated when it changes. Index only testimonies eligible under the public access rule (section 3); an active hold excludes a testimony even when its revision pointer is unchanged.

## 8. Open questions

1. [x] Vocabulary structure: named enumerations with `other` and free text for open vocabularies (section 1.5, 2026-11-19). The activity domain list is settled (section 1.5.1, 2026-11-28); wording and translation review of labels remains part of #27.
2. [x] Contributors edit their pending submission freely; there is no "request changes" step, and pending revisions are reviewed together (section 2.5, 2026-11-19).
3. [x] Moot: there are no moderator redactions (section 2.5, rule 9).
4. [x] The maximum lengths in section 2 are accepted, and the authorship fields were extended by the owner (sections 2.6 and 2.7, 2026-11-19).
5. [x] Moot: there are no redaction notes (section 2.5, rule 9).
6. [x] Moved: filters belong to the [browsing and filters](browsing-and-filters.md) spec, which has no threshold (2026-11-19).
7. [x] A previously published testimony in `awaiting-edit` stays hidden, with one email to the contributor carrying the moderator's message (section 2.5, rule 6, 2026-11-19; state clarified 2026-11-28). Its retention, and that of never-published returned submissions, is in the [retention schedule](retention.md), rows 9 and 31.
