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
| `public_id` | Canonical positive decimal identifier ([identifiers](identifiers.md), section 1.1) | `text`, with a pattern check | String |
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

Descriptive vocabularies, the ones contributors choose from to describe themselves or their testimony, are named enumerations: defined once in the model, with stable codes and proposed English labels, and referred to by name (owner decision, 2026-11-19). Labels are reviewed and translated in the frontend work (#27); codes do not change once published. Lifecycle values such as states and statuses stay inline `enum(...)` lists on their objects.

Rule for open vocabularies: a vocabulary that describes the world cannot be complete, so it ends with `other`. The field using may have a companion `<field>_note` of type `line(200)?`, an optional free-text comment, independent of the value chosen: a contributor may choose `other` without a note, or any value with one to add precision. Only include it when the information to convey important enough that "other" warrants explanation and additional detail is useful. Vocabularies that are closed by definition (a numeric scale, or categories defined by the constitution) have no `other`, and say why.

| Enumeration | Codes and proposed labels | Open |
| --- | --- | --- |
| `IdentityMode` | `named` "Under my name"; `pseudonymous` "Under a pseudonym"; `anonymous` "Anonymously" | No: exhaustive by definition |
| `AgeRange` | `18-24`, `25-34`, `35-44`, `45-54`, `55-64`, `65-74`, `75-plus` "75 and over" | No |
| `OrganizationType` | `none` "No organization"; `self-employed` "Self-employed"; `company` "Company"; `public-sector` "Public sector"; `education` "Education or research"; `non-profit` "Non-profit"; `other` "Other" | Yes |
| `RelationshipToAI` | `user` "I use AI"; `non-user` "I don't use AI"; `refuser` "I refuse to use AI"; `builder` "I build AI"; `researcher` "I study AI"; `affected-by` "I am affected by AI"; `unsure` "Unsure"; `other` "Other" | Yes |
| `ActivityDomain` | See section 1.5.1 | Yes |
| `AIUseFrequency` | `never` "I've never used it."; `tried` "I've tried it, but I don't use it now."; `rarely` "I use it rarely."; `sometimes` "I use it sometimes."; `often` "I use it often."; `almost_always` "I use it almost all the time."; `unsure` "I'm not sure." | No: present in this order |
| `Attitude` | `enthusiastic` "Enthusiastic"; `positive` "Positive"; `mixed` "Mixed"; `indifferent` "Indifferent"; `negative` "Negative"; `hostile` "Hostile"; `unsure` "Unsure"; `other` "Other" | Yes |
| `AIUse` | See [AI-use categories](data-model/AuthorshipDisclosure.md#ai-use-categories) | Yes: the contributor may report multiple kinds of use |
| `TranslationProducer` | `contributor` "The contributor"; `project-human` "A person, for the project"; `machine` "Machine translation" | No: exhaustive by definition |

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

The filename is the model name used in `ref(...)` or in a named structured type. Section numbers are retained here for existing references.

| Section | Model | Contents |
| --- | --- | --- |
| 2.1 | [Account](data-model/Account.md) | Account |
| 2.2 | [SignInToken](data-model/SignInToken.md) | Sign-in token |
| 2.3 | [Testimony](data-model/Testimony.md) | Testimony |
| 2.4 | [PublicIdentity](data-model/PublicIdentity.md) | Public identity |
| 2.5 | [Revision](data-model/Revision.md) | Revisions, review and the public timeline |
| 2.6 | [AuthorshipDisclosure](data-model/AuthorshipDisclosure.md) | Authorship and AI-use disclosure |
| 2.7 | [StructuredTestimonyFields](data-model/StructuredTestimonyFields.md) | Structured testimony fields |
| 2.8 | [ConsentRecord](data-model/ConsentRecord.md) | Consent and age record |
| 2.9 | [Translation](data-model/Translation.md) | Translation |
| 2.10 | [ModerationRecord](data-model/ModerationRecord.md) | Moderation record |
| 2.11 | [Notice](data-model/Notice.md) | Notice |
| 2.12 | [WithdrawalRequest](data-model/WithdrawalRequest.md) | Withdrawal request |
| 2.14.1 | [ContextDocument](data-model/ContextDocument.md) | Context document |
| 2.14.2 | [ReferenceRecord](data-model/ReferenceRecord.md) | Reference record |
| 2.15 | [Edition](data-model/Edition.md) | Edition |

## 3. Design

### 3.1. General rules

- **Rate-limit counters:** keyed by account or by a keyed hash of the IP address, with a salt rotated at least daily, so stored keys cannot be reversed into addresses. Retention is the counting window only, at most 24 hours.
- **Derived identifiers:** any value derived from an email or IP address is a keyed HMAC, whose key is held outside the database, never a plain hash. An unkeyed hash of a small input space can be reversed ([privacy research](../../research/privacy-failures.md), R14.3).
- **No uploads:** the MVP accepts text only, so there are no images or documents whose metadata (EXIF, GPS, document properties) could identify the contributor. If uploads are ever added, that metadata must be stripped and files re-encoded at intake (R14.4).
- **Admin audit log:** actor, action, object reference and time, append-only (threat model, section 3.2). Never contains testimony text or emails.
- **Sessions:** framework-managed, server-side and revocable.

## 3.2. Relationships and linkability

- Account to testimony is private, and one-to-one (section 2.3). No public page, export, URL or identifier reveals the account.
- Public IDs are assigned in one sequence at first publication. They reveal allocation order but do not encode account identity or account-specific numbering.
- Moderators see the account link only where needed: restriction and withdrawal verification.

## 3.3. Edition periods

Accepted by the owner (2026-11-19).

1. A testimony belongs to the period of its `received_at` instant: the period whose cutoff is the next 31 December, in UTC. This follows plan section 19, where a submission received after the cutoff "becomes part of a subsequent archival period".
2. Editions are cumulative: each holds every eligible testimony received up to its cutoff ([ADR 0026](../decisions/0026-cumulative-editions-and-rehearsal-cutoff.md)). An edition cannot be built while any testimony received up to its cutoff has a pending revision: the build refuses to start and lists them. The moderation queue therefore separates pending reviews of testimonies received up to the cutoff from those received after it, and shows the first group first, so that the edition's backlog is visible and cleared with priority. The edition is then built, for example in the following January.
3. The edition period is public, because readers and researchers need to know which time capsule a testimony belongs to. It reveals no more than the publication date already does.

## 3.4. Retention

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

## 3.5. Search

Full-text search uses PostgreSQL per-language configurations: `french` and `english` for those languages, and `simple` for languages without a stemmer (ADR 0010). The search vector is derived from the current approved public version and updated when it changes. Index and return only testimonies eligible under the [shared public eligibility rule](data-model/Testimony.md#232-state-transitions).

## 3.6. Public read boundary

The domain defines public eligibility independently of persistence. The PostgreSQL adapter implements that rule in a filtered, non-materialized public read view, restricted to the approved revision and the public field allow-list. Public pages, data endpoints, search results and new-edition selection read through that boundary, not directly from the underlying tables. Private contributor and moderation reads use separately authorized paths.

Use a restricted database role for public reads, with access to the view but no direct access to private base tables. A view without that permission boundary is a query convention, not a database-enforced restriction. Verify that the adapter's results match the domain eligibility rule; the view does not replace the domain policy or couple business logic to SQL.

A computed eligibility column alone is insufficient because callers can ignore it. Neither a view nor a computed column revokes already generated output: visibility changes must also invalidate caches and static renderings. Edition builders recheck eligibility before publishing a new package. Already published editions follow the separate hiding, withdrawal and privacy-revision rules.
