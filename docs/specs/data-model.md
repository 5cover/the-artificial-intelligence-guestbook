# Data model and testimony lifecycle

Issue: #14

Basis: [founding plan](../plans/main.md); the [constitution](../constitution/README.md); [ADR 0003](../decisions/0003-email-magic-link-auth.md), [ADR 0006](../decisions/0006-archive-first-replaceable-application.md), [ADR 0009](../decisions/0009-testimony-licensing.md), [ADR 0010](../decisions/0010-stack-django-postgresql.md), [ADR 0013](../decisions/0013-legal-bases-and-minors.md); [identifiers](identifiers.md); [threat model](threat-model.md); [legal research](../research/legal-landscape.md).

This model is conceptual. It names objects, fields, types, policies, constraints and transitions, not database tables. The Django implementation (#21) and the archive format (#13) must both conform to it. Field names are given in `snake_case` because they become identifiers in code and in exports.

## Conventions

### Field policies

Each field has a conceptual type and a policy. The type defines its values; the policy states what may be done with them and which lifecycle rules apply. A policy combines a kind below with the applicable shared or entity-local explanation. A name in parentheses selects an explanation defined alongside that entity's fields; a bare kind uses the entity's explanation. `publishable(date)` is the shared UTC-date projection. An entity may define a local name for a reusable policy, including one that narrows or adds a condition to the shared kind. The field's notes and the entity's constraints and state rules apply as well.

Kind|Shared meaning|What its explanation must identify
-|-|-
`publishable`|A value or permitted projection may be public when its source is eligible; it is not public merely because it exists.|Purpose, eligibility and permitted representation; private access before or outside public eligibility; retention and deletion rules.
`managed`|Not publishable by default; used by authorized service or operational workflows.|Purpose and authorized access or permitted response, and retention and deletion rules.
`ephemeral`|Non-public data with a bounded useful lifetime.|Purpose and authorized access; validity and earlier invalidation; cleanup deadline and mechanism.
`evidence`|Non-public data retained to demonstrate a decision, authorization or duty.|Purpose and authorized access; what is reduced or retained, the event starting the clock, and deletion rule.
`restricted`|Non-public data with a narrower access purpose than ordinary service or moderation work.|Permitted purpose and access boundary; retention trigger, period and deletion rule.

Explanations can refer to an existing named rule or retention schedule row rather than repeat it. Identify personal-data context, including known direct identifiers or linkability and cases where it depends on the value; a shared entity explanation can cover multiple fields. State when an obligation is not yet specified; do not treat silence as unrestricted access, permission to publish, indefinite retention or a legal conclusion. Personal data can appear under any kind, including `publishable`, and depends on content and linkability; the policy must account for the applicable privacy obligations, not infer them from the kind. A structured value used in more than one context follows the applicable containing policy and its own restrictions.

Rules:

1. Public views and editions use an explicit allow-list of permitted `publishable` fields and projections. Eligibility, authorization, permitted transformations and retention apply to each source instance. A pending candidate is not public merely because its fields are publishable; a publishable reference permits the specified target projection, not the internal reference value.
2. A field without a type or an explained policy is a defect. Automated checks must detect missing policies and reject unknown policy names; output and access tests must detect values or representations that are not allowed by the effective policy ([threat model](threat-model.md#data-leaving-the-system)). Checks identify the source object and field, not a bare field name that another object may legitimately use.
3. Changing a field's type or policy is a data-model change. Policy declarations do not themselves enforce access, eligibility or deletion: the responsible domain operation, persistence adapter and output boundaries must enforce the named rules, with tests for actual effects. A prototype label or column comment is not proof of enforcement.

### Named durations

Policies and retention rules reuse these durations by purpose, not by the number of days or years. A duration is not by itself a retention policy: the rule using it must say when its clock starts, what invalidates or ends the data, the cleanup mechanism and any applicable hold. Equal values do not make unrelated purposes or access rights interchangeable.

Name|Duration|Existing use
-|-|-
`sign-in-validity`|15 minutes|Sign-in link validity
`sign-in-cleanup-limit`|24 hours|Maximum sign-in token cleanup window
`rate-limit-max-window`|24 hours|Maximum rate-limit counting window
`parental-confirmation-validity`|30 days|Parental confirmation link and request
`advance-notice`|30 days|Account and returned-submission reminders where specified
`error-report-retention`|30 days|Error reports
`backup-retention`|30 days|Backup rotation and object-lock window
`returned-submission-grace`|6 months|Returned never-published submission inactivity period
`inactive-account-grace`|1 year|Inactive account with no submission
`routine-case-retention`|1 year|Ordinary moderation, notice and service-case records where specified
`correspondence-retention-limit`|1 year|Other project mailbox correspondence
`other-account-identification-retention`|1 year|Other covered account data, if collected
`content-operation-identification-retention`|1 year|Covered content-operation identification records
`closed-account-identification-retention`|5 years|Account identification record after closure
`compliance-evidence-retention`|5 years|Specified consent and withdrawal evidence

The named values consolidate existing durations without changing their current triggers or periods. A policy can select another explicit duration when justified; it must explain the difference. Physical cleanup after a validity deadline does not extend the validity of a credential. The [retention schedule](retention.md#schedule) records the data categories, clock triggers and mechanisms; do not infer those from the duration name.

### Conceptual types

Every field has one of these types or a named structured value defined in the specification. A named structured value contains its own fields; unlike `ref(Object)`, it is not a reference to a separate record. The type fixes the allowed values and their form in editions.

Type|Values|PostgreSQL|In editions (JSON)
-|-|-|-
`id`|Opaque internal identifier, a positive integer|`bigint` identity|Never exported
`ref(Object)`|Reference to another object's `id`; target deletion is blocked while referenced|`bigint` foreign key|Never exported
`ref(Object, nullify)`|Reference to another object's `id`; deleting the target clears this reference|Nullable `bigint` foreign key|Never exported
`public_id`|Canonical positive decimal identifier ([identifiers](identifiers.md#public-id-syntax))|`text`, with a pattern check|String
`text(max)`|Unicode text in NFC, line feeds allowed, no other control characters, 1 to `max` code points|`text`, with length and character checks|String
`line(max)`|As `text(max)`, but without line feeds and without leading or trailing whitespace|`text`, with checks|String
`markdown(max)`|As `text(max)`, interpreted as CommonMark 0.31.2 ([Testimony text format](data-model/Testimony.md#text-format)). The stored value is the source text.|`text`, with checks|String, the source text
`nat`|Integer, 0 or more|`integer`, with a check|Integer
`pos`|Integer, 1 or more|`integer`, with a check|Integer
`year`|Gregorian year, 2026 or later|`smallint`, with a check|Integer
`bool`|True or false|`boolean`|`true` or `false`
`enum(a, b, ...)`|One of the listed codes. Codes are stable, lowercase ASCII with hyphens; labels are localized separately. Used for lifecycle and technical values.|`text`, with an `IN` check|String
`enum(Name)`|A value of the named enumeration `Name`, defined once in [Named enumerations](#named-enumerations) and reused wherever it appears|`text`, with an `IN` check|String
`set(enum)`|A set of codes, without order or duplicates|`text[]`, with checks|Array, sorted, unique items
`set(ref(Object))`|A set of references to existing objects; target deletion is blocked while referenced|Child relation with foreign keys|Never exported
`list(T)`|An ordered list of values of type `T`|`jsonb` or a child table|Array
`instant`|A point in time, to the microsecond, in UTC ([Time](#time))|`timestamptz`|Never exported
`date`|A calendar date in the Gregorian calendar, as a UTC day ([Time](#time))|`date`|`YYYY-MM-DD`
`email`|An email address, lowercased, validated by the framework's validator|`text`, with a lowercase check|Never exported
`url`|An absolute `https` or `http` URL, at most 2,000 characters|`text`, with checks|String
`lang`|A BCP 47 language tag in canonical case|`text`, with a pattern check|String
`country`|An ISO 3166-1 alpha-2 code, uppercase|`text`, with a pattern check|String
`hash`|A keyed hash or digest, as bytes|`bytea`|Lowercase hexadecimal, where exported

A type followed by `?` is optional: the value may be absent. In PostgreSQL an absent value is `NULL`. In editions it is omitted, never written as `null` ([archive format](archive-format.md#testimony-record)). A type without `?` is required (`NOT NULL`).

`ref(Object, nullify)` always has `?`: after target deletion the reference is absent. Plain `ref(Object)` and members of `set(ref(Object))` default to restrictive deletion. No reference cascades deletion of its owner or its target. Domain operations still decide when records are deleted, cleared or retained; referential actions are a backstop, not a substitute for the deletion lifecycle.

Prefix a type with `unique` followed by a space when no two records of the same object type may have the same value for that field. On an optional type, such as `unique ref(Account)?`, uniqueness applies only to present values; any number of records may omit the field. Do not repeat single-field uniqueness in notes or constraints. Keep uniqueness of a combination of fields in the constraints, since it does not make any member individually unique.

Prefix a type with `derived` when the field is computed from its stated source facts and cannot be written independently. Its type, policy, presence and export rules still apply. The model specifies the result, not a particular query, database-generated column or other implementation mechanism. A derived reference does not prescribe a separately stored foreign key. Its source facts and their constraints must provide the stated relationship. Independently maintained copies must not become competing authorities.

Test each derived field against its source facts, including changes and absence, and test the actual public and edition outputs where it is exported. A derived field does not bypass eligibility, authorization or permitted transformations.

`text`, `line` and `markdown` without a `(max)` use the same format rules but specify no field-specific length limit.

Lengths in `text(max)`, `line(max)` and `markdown(max)` count Unicode code points, not bytes, so that scripts outside ASCII are not penalized. The storage cost of the worst case is bounded anyway: at most 4 bytes per code point, 200 KB for a 50,000-code-point body. A user-perceived character made of several code points (some emoji and combined accents) counts as several.

No field in the model needs a real number. If one ever does, it uses `numeric`, never floating point, so that values survive export and re-import unchanged.

### Time

1. Events are stored as instants, never as dates, even where only a date is ever shown. Precision is reduced when data is published or exported, not when it is stored. Instants keep events on the same day in their true order, and give exact times where a dispute or a legal request needs them. The `date` type is kept for calendar concepts that are dates by nature, such as an edition cutoff.
2. Instants are taken from the server's clock, kept synchronized by NTP, and stored in UTC. The database session time zone is UTC.
3. No user time zone is collected or stored. It is not needed to run the service, and it would be one more piece of personal data.
4. A public or exported date derived from an instant, such as the publication date, is the UTC calendar date of that instant. Fields whose policy permits only the date are exported under the same name with `_at` replaced by `_on`, for example `published_at` as `published_on`.
5. Public data carries dates, never times of day ([threat model](threat-model.md#content)). Because a date without a time cannot be converted to another time zone, public pages show the UTC date as is, with "UTC" stated in a tooltip or a note. A testimony published shortly after midnight in Paris therefore carries the previous day's date. The methodology page says so.
6. Private views of the contributor's own account and testimonies show exact instants converted to the browser's time zone, with the UTC value in a tooltip. The conversion happens in the browser and is never sent back.
7. Edition README date wording follows the [archive format](archive-format.md#readme-coverage-statement).

### Constraints

The aim is that invalid states cannot be stored, not merely that the application avoids them.

1. **Within one object:** state-dependent field presence is defined by its presence matrix ([State and field presence](#state-and-field-presence)). A constraint line states a rule that holds in every state of its object, and it does not name a state value of the object it constrains. Rules that depend on the object's state belong to its presence matrix, its transition rules or its access rules. A constraint may name the state of an object it references, because that is a rule across objects. Implementing these rules as database constraints belongs to the persistence adapter; the specification does not prescribe their SQL expressions or how many checks implement them. The [invariant check](invariants.md#checks) reports constraint lines that name their own object's states.
2. **Across rows:** a unique or partial unique index allows at most one row per value; it cannot require that a row exists. A rule of the form "exactly one" therefore names a second mechanism for the other half (a row check on the same row, a domain check, or a deferred constraint). Nullable unique references express at most one referencing row. References are foreign keys.
3. **Across objects, and transitions:** rules that span several objects (for example "an under-16 submission publishes no link", which joins the consent record) and the permitted testimony transitions ([Testimony state transitions](data-model/Testimony.md#state-transitions)) are enforced in the domain layer, not by triggers. Triggers would duplicate the domain logic in a second language for little extra safety.
4. Every constraint, at every level, has a test that tries to create the invalid state and expects a failure.

#### State and field presence

Name an object's lifecycle field `state`. Where field presence varies by state, list affected fields down the left and possible states across the top. A state may have separate columns for cases that depend on its history without introducing new state values. Fields omitted from the matrix follow their declared types in every state.

- **Required:** the field must have a value.
- **Optional:** the field may have a value or be absent. If the cell names a condition, the field is absent unless that condition holds.
- **Absent:** the field must have no value.

The matrix is the sole definition of state-dependent presence for that object. Do not restate its cells as separate boolean constraints. Keep other rules, such as uniqueness, value comparisons, and cross-object rules, outside the matrix. A matrix describes valid snapshots, not allowed transitions; check the transition rules separately to ensure that every permitted transition yields a valid snapshot.

### Named enumerations

Descriptive vocabularies, the ones contributors choose from to describe themselves or their testimony, are named enumerations: defined once in the model, with stable codes and proposed English labels, and referred to by name. Labels are reviewed and translated in the frontend work (#27); codes do not change once published. Lifecycle values such as states and statuses stay inline `enum(...)` lists on their objects.

Rule for open vocabularies: a vocabulary that describes the world cannot be complete, so it ends with `other`. A field using it may have a companion `<field>_note` of type `line(200)?`, an optional free-text comment independent of the value chosen: a contributor may choose `other` without a note, or any value with one to add precision. Include the note only when the field conveys enough information that both an explanation of `other` and additional detail are useful. Vocabularies that are closed by definition (a numeric scale, or categories defined by the constitution) have no `other`, and say why.

Enumeration|Codes and proposed labels|Open
-|-|-
`IdentityMode`|`named` "Under my name"; `pseudonymous` "Under a pseudonym"; `anonymous` "Anonymously"|No: exhaustive by definition
`OrganizationType`|`none` "No organization"; `self-employed` "Self-employed"; `company` "Company"; `public-sector` "Public sector"; `education` "Education or research"; `non-profit` "Non-profit"; `other` "Other"|Yes
`RelationshipToAI`|`user` "I use AI"; `non-user` "I don't use AI"; `refuser` "I refuse to use AI"; `builder` "I build AI"; `researcher` "I study AI"; `affected-by` "I am affected by AI"; `unsure` "Unsure"; `other` "Other"|Yes
`ActivityDomain`|See [Activity domains](#activity-domains)|Yes
`AIUseFrequency`|`never` "I've never used it."; `tried` "I've tried it, but I don't use it now."; `rarely` "I use it rarely."; `sometimes` "I use it sometimes."; `often` "I use it often."; `almost-always` "I use it almost all the time."; `unsure` "I'm not sure."|No: present in this order
`Attitude`|`enthusiastic` "Enthusiastic"; `positive` "Positive"; `mixed` "Mixed"; `indifferent` "Indifferent"; `negative` "Negative"; `hostile` "Hostile"; `unsure` "Unsure"; `other` "Other"|Yes
`AIUse`|See [AI-use categories](data-model/AuthorshipDisclosure.md#ai-use-categories)|Yes: the contributor may report multiple kinds of use

#### Activity domains

A broad, self-described category for the contributor's principal activity, whether paid or unpaid. It describes what the contributor does, not their employer's industry, employment status or the testimony's topic. Preserve these stable codes and definitions in the edition's schema documentation. New codes must not change the meaning of existing ones.

Code|English label|Meaning
-|-|-
`education`|Education and learning|Teaching, training, studying or supporting people who learn.
`health-care`|Health and care|Providing health services or caring for people, including unpaid caregiving.
`science`|Natural and social sciences|Studying the natural world or human societies through scientific inquiry.
`technology`|Computing and technology|Developing or operating software, computing systems or digital services.
`engineering`|Engineering and manufacturing|Designing or making physical products, equipment and production systems.
`construction`|Construction and maintenance|Building, repairing or maintaining buildings and other physical structures.
`agriculture-environment`|Agriculture, food production and the environment|Growing or raising food, managing land or caring for the natural environment.
`transport-infrastructure`|Transport, energy and infrastructure|Moving people or goods, providing energy or operating essential infrastructure.
`arts-media`|Arts, culture and media|Creating, producing or sharing artistic, cultural or journalistic work.
`commerce-services`|Trade, hospitality and customer services|Selling goods or providing hospitality and other customer-facing services.
`business-finance`|Business, finance and administration|Managing organizations or carrying out financial or administrative work.
`law-public-service`|Law, government and public service|Practising law, working in government or delivering public services.
`community`|Community and social services|Organizing community activity or providing social support.
`other`|Other|The activity does not fit a listed category.

## Objects

The filename is the model name used in `ref(...)` or in a named structured type.

Model|Contents
-|-
[Account](data-model/Account.md)|Account
[SignInToken](data-model/SignInToken.md)|Sign-in token
[IdentificationRecord](data-model/IdentificationRecord.md)|Restricted identification data required of hosting services
[Testimony](data-model/Testimony.md)|Testimony
[PublicIdentity](data-model/PublicIdentity.md)|Public identity
[Revision](data-model/Revision.md)|Revisions, review and the public timeline
[AuthorshipDisclosure](data-model/AuthorshipDisclosure.md)|Authorship and AI-use disclosure
[ConsentRecord](data-model/ConsentRecord.md)|Consent and age record
[ParentalRequest](data-model/ParentalRequest.md)|Pending parental confirmation
[ModerationRecord](data-model/ModerationRecord.md)|Moderation record
[Notice](data-model/Notice.md)|Notice
[OutboxMessage](data-model/OutboxMessage.md)|Mail waiting to be sent, and the outcome of its send
[WithdrawalRequest](data-model/WithdrawalRequest.md)|Withdrawal request
[OperatorCase](data-model/OperatorCase.md)|Private back-office work, with its events
[ContextDocument](data-model/ContextDocument.md)|Context document
[ReferenceRecord](data-model/ReferenceRecord.md)|Reference record
[Edition](data-model/Edition.md)|Edition

## Design

### General rules

- **Rate-limit counters:** keyed by account or by a keyed hash of the IP address, with a salt rotated at least daily, so stored keys cannot be reversed into addresses. Retention follows the counting window in the [schedule](retention.md#schedule), row 19.
- **Derived identifiers:** any value derived from an email or IP address is a keyed HMAC, whose key is held outside the database, never a plain hash. An unkeyed hash of a small input space can be reversed ([privacy research](../research/privacy-failures.md), R14.3).
- **No uploads:** the MVP accepts text only, so there are no images or documents whose metadata (EXIF, GPS, document properties) could identify the contributor. If uploads are ever added, that metadata must be stripped and files re-encoded at intake (R14.4).
- **Sessions:** framework-managed, server-side and revocable.

### Relationships and linkability

- Account to testimony is private, and one-to-one ([Testimony](data-model/Testimony.md)). No public page, export, URL or identifier reveals the account.
- Public IDs are assigned in one sequence at first publication. They reveal allocation order but do not encode account identity or account-specific numbering.
- Moderators see the account link only where needed: restriction and withdrawal verification.

### References and deletion

Each reference between objects is listed here once, with what happens to the referencing row when its target is deleted. A restrictive reference blocks deleting its target until the referencing row is cleared or deleted. A nullable reference, marked `nullify`, is cleared by the database when its target is deleted. Object pages state what a reference means and when it is present, not how its target's deletion proceeds. The [erase order](deletion-lifecycle.md#erase-order) is the sequence of these actions for a testimony.

Owner|Field|Target|On target deletion|Step or condition
-|-|-|-|-
Testimony|`account`|Account|Restrictive|Cleared on withdrawal, and before the account row is deleted in account closure
Testimony|`archived_revision`|Revision|Restrictive|Cleared at erase step 1
Testimony|`active_legal_hold`|ModerationRecord|Restrictive|Erasure waits until no hold is active; a `lift-hold` decision clears it
Revision|`testimony`|Testimony|Restrictive|Revision rows are deleted at erase step 5
Revision|`review_record`|ModerationRecord|Restrictive|Cleared before an inactive record is deleted at its retention limit, and at erase step 4
ParentalRequest|`revision`|Revision|Restrictive|Deleted at erase step 2
ConsentRecord|`testimony`|Testimony|Restrictive|Deleted or reduced at erase step 3
ConsentRecord|`revision`|Revision|Nullify|Cleared when the revision row is deleted at erase step 5
ModerationRecord|`testimony`|Testimony|Restrictive|Cleared at erase step 4, unless an open case or legal hold requires it
ModerationRecord|`account`|Account|Restrictive|Cleared before the account row is deleted
ModerationRecord|`revision`|Revision|Nullify|Cleared when the revision row is deleted at erase step 5
ModerationRecord|`purged_revisions`|Revision, as a set|Restrictive|Blocks erase step 5 until the purge record is deleted ([open question](deletion-lifecycle.md#open-questions))
OperatorCase|`target_testimony`|Testimony|Nullify|Cleared when the testimony row is deleted
OperatorCase|`target_revision`|Revision|Nullify|Cleared when the revision row is deleted at erase step 5
WithdrawalRequest|`testimony`|Testimony|Restrictive|Cleared at erase step 4, when the request completes
OutboxMessage|`account`|Account|Nullify|Cleared when the account row is deleted; a pending message then uses its `recipient_email` or is withheld

### Edition periods

1. A testimony belongs to the period of its `received_at` instant: the period whose cutoff is the next 31 December, in UTC. This follows [founding plan: Annual archival editions](../plans/main.md#annual-archival-editions), where a submission received after the cutoff "becomes part of a subsequent archival period".
2. Editions are cumulative: each holds testimonies received up to the cutoff and eligible at the edition's snapshot instant ([ADR 0033](../decisions/0033-freeze-editions-and-separate-privacy-corrections.md)). Use the latest approved public revision at that instant. Pending edits do not block the build; unresolved first submissions are absent and can enter a later edition. Prioritize their review and state this coverage in the edition.
3. The edition period is public, because readers and researchers need to know which time capsule a testimony belongs to. It reveals no more than the publication date already does.

### Retention

The [retention schedule](retention.md#schedule) owns both periods and the events that start them. Model fields and lifecycle rules identify the events; they do not define a second retention clock table.

### Search

Full-text search uses PostgreSQL per-language configurations: `french` and `english` for those languages, and `simple` for languages without a stemmer (ADR 0010). The search vector is derived from the current approved public version and updated when it changes. Index and return only testimonies eligible under the [shared public eligibility rule](data-model/Testimony.md#state-transitions).

### Public read boundary

The domain defines public eligibility independently of persistence. The PostgreSQL adapter implements that rule in a filtered, non-materialized public read view, restricted to the approved revision and the public field allow-list. Public pages, data endpoints, search results and new-edition selection read through that boundary, not directly from the underlying tables. Private contributor and moderation reads use separately authorized paths.

Use a restricted database role for public reads, with access to the view but no direct access to private base tables. A view without that permission boundary is a query convention, not a database-enforced restriction. Verify that the adapter's results match the domain eligibility rule; the view does not replace the domain policy or couple business logic to SQL.

A computed eligibility column alone is insufficient because callers can ignore it. Neither a view nor a computed column revokes already generated output: visibility changes must also invalidate any public derivative. Edition builders recheck eligibility before publishing a new package. Already published editions follow the separate hiding, withdrawal and privacy-revision rules.
