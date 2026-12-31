# Archive format and edition packaging (v0)

Format version: 0, unstable until the rehearsal edition (#38).

Issue: #13

Basis: [archival model](../constitution/archival-model.md); [ADR 0006](../decisions/0006-archive-first-replaceable-application.md); [ADR 0009](../decisions/0009-testimony-licensing.md); [data model](data-model.md); [identifiers](identifiers.md); [deletion lifecycle](deletion-lifecycle.md); [domain and persistence research](../research/domain-and-persistence.md#practices-of-long-lived-archives); plan sections 19, 20 and 23.

The archive is the primary deliverable. This format is specified independently of the application. A future custodian must be able to read an edition with nothing but a text editor, and to verify it with common tools, without the Guestbook software (archival model, principle 5).

## Principles

1. **Plain and redundant.** Every testimony is present as structured data (JSON) and as plain text. A static HTML rendering is added for readers. Losing the ability to parse one form leaves the others.
2. **Self-describing.** Each edition carries its own documentation, schema and licence. Nothing needed to understand it lives only on the website.
3. **Publishable data only.** An edition is built from the data model's allow-list of permitted `publishable` fields and projections ([field policies](data-model.md#field-policies)). Eligibility and each field's policy apply; non-publishable values never enter it.
4. **Verifiable.** BagIt manifests cover every payload file and tag manifests cover the bag's tag files; a detached signature authenticates the SHA-512 tag manifest. The signature itself is verified separately and is not included in its own manifest.
5. **Revisable for privacy.** An edition can be superseded by a privacy revision. Each revision is a complete, independent package.
6. **Stable names.** File and field names come from the identifiers and the data model, and do not change between editions without a schema version change.

There is no publication embargo for individual testimonies. Editions receive no DOI: persistent DOI records cannot be removed when an edition must be superseded for privacy ([domain and persistence research](../research/domain-and-persistence.md#persistent-identifiers-and-url-stability)).

## Package

An edition revision is one BagIt bag (RFC 8493), named `the-ai-guestbook-<edition-id>`, for example `the-ai-guestbook-2027.0`.

```text
the-ai-guestbook-2027.0/
  bagit.txt
  bag-info.txt
  manifest-sha512.txt
  manifest-sha256.txt
  tagmanifest-sha512.txt
  tagmanifest-sha256.txt
  tagmanifest-sha512.txt.sig          detached signature ([Integrity and signature](#integrity-and-signature))
  data/
    README.txt                        what this archive is and covers, in English ([README coverage statement](#readme-coverage-statement))
    README.fr.txt                     the same in French
    LICENSE.txt                       licences of the compilation and its parts ([Licence file](#licence-file))
    CHANGELOG.txt                     revision history of this edition
    schema/
      README.txt                      field-by-field description in plain text
      testimony.schema.json           JSON Schema (draft 2020-12)
      index.schema.json
      withdrawals.schema.json
      context.schema.json
      reference.schema.json
    testimonies/
      <public-id>.json                one record per testimony ([Testimony record](#testimony-record))
      <public-id>.txt                 plain-text rendering ([Plain-text rendering](#plain-text-rendering))
    index.json                        metadata of every included testimony ([Index](#index))
    withdrawals.json                  withdrawal list ([Withdrawal list](#withdrawal-list))
    context/
      <slug>.<language>.json          structured document and metadata
      <slug>.<language>.html          context documents, derived reading form
      <slug>.<language>.txt           plain-text rendering
      <slug>.<language>.md            canonical source as authored (CommonMark)
    references/
      <slug>.json                     reference shelf records
    html/
      index.html                      static rendering, no JavaScript, relative links
      testimonies/<public-id>.html
    provenance.json                   how this package was built ([Provenance](#provenance))
```

Freeze the context pages reviewed for the edition's period, including their bibliographies, dates and any AI-use disclosures. The HTML and plain-text renderings include that information and can be read without the live site ([ADR 0019](../decisions/0019-context-pages.md)).

Each context JSON record contains `format_version` and the public fields of [ContextDocument](data-model/ContextDocument.md), including the canonical Markdown `body`; the `.md` file contains that same body. Each reference JSON record contains `format_version` and the public fields of [ReferenceRecord](data-model/ReferenceRecord.md). Optional fields are omitted, not `null`. The context and reference schemas in `data/schema/` validate the edition records and the corresponding live data URLs. These files are generated from the same source records as the human renderings, not maintained separately.

Encoding rules for every file the project writes:

- UTF-8 without a byte-order mark, Unicode NFC, LF line endings, a final newline;
- JSON as RFC 8259, with object keys in a fixed order;
- dates in ISO 8601 date format (`2027-03-14`), never with a time of day;
- language tags as BCP 47;
- country codes as ISO 3166-1 alpha-2.

### Serialization for download

1. The bag is serialized as a POSIX `tar` archive (pax format) compressed with gzip (RFC 1952), named `the-ai-guestbook-2027.0.tar.gz`. Both are readable by standard tools on every common system.
2. The first release offers one gzip serialization. Use a standard gzip encoder and record the completed download's digest and size in the external editions registry. Additional compression formats and tuning are deferred ([delivery roadmap](../roadmap.md#deferred-capabilities)).
3. Keep the serialization reproducible from the frozen bag. Tar member order and metadata are fixed by the builder and documented in `data/schema/README.txt`.

### Size

Watch the completed bag size and download size at each edition. Add another serialization only if observed size or reader needs justify maintaining and revising it.

### `bag-info.txt`

Standard BagIt fields plus edition fields:

```text
Source-Organization: The Artificial Intelligence Guestbook
Contact-Email: contact@theaiguestbook.org
External-Identifier: the-ai-guestbook-2027.0
External-Description: Annual edition (time capsule) of The Artificial Intelligence Guestbook, a human time capsule of the AI era.
Bagging-Date: 2028-01-20
Bag-Group-Identifier: the-ai-guestbook
Edition-Id: 2027.0
Edition-Cutoff: 2027-12-31
Edition-Supersedes: none
Format-Version: 0
Payload-Oxum: <octets>.<files>
```

The BagIt fields come from RFC 8493. The `Edition-*` and `Format-Version` fields are this project's own extension. They are documented in `data/schema/README.txt`.

Bag rules ([archive-failures research](../research/archive-failures.md#format-and-content)):

- payload and tag manifests are written in both SHA-512 and SHA-256, so that either common validator can check the bag;
- there is no `fetch.txt`: the bag is complete, and every payload file appears in every manifest;
- canonical content is UTF-8 plain text and JSON. Testimony bodies are CommonMark 0.31.2 source text ([Testimony text format](data-model/Testimony.md#text-format)): they are canonical as plain text, readable without any rendering, and the variant is declared in every record (`body_format`), which answers the concern that Markdown has no single standard (archive-failures research, section 3.19). The HTML rendering is derived. No database dump or application-specific serialization is canonical. The first edition has no duplicate CSV exports ([ADR 0032](../decisions/0032-simplify-first-release-and-defer-translations.md)).

### README coverage statement

`README.txt` and `README.fr.txt` state, in plain language:

- what the archive is;
- the period and cutoff the edition covers;
- how many testimonies it contains;
- what it excludes: unmoderated and rejected testimony content, withdrawn testimony content, and all private data; withdrawal identifiers and content-free tombstones remain;
- its licences;
- that every date is a Gregorian calendar date in UTC ([data model](data-model.md#time));
- that display names are given by contributors and not verified ([reports](reports.md#impersonation));
- that a missing AI-use disclosure means the contributor did not disclose their use, not that they used no AI;
- the single downloadable package ([Serialization for download](#serialization-for-download));
- how to verify the package ([Integrity and signature](#integrity-and-signature)), and how to cite the edition and a testimony;
- its relation to earlier revisions;
- the withdrawal policy, including that copies distributed before a revision cannot be recalled.

A collection that does not say what it holds cannot be trusted later (archive-failures research, lessons on coverage).

## Testimony record

One JSON object per testimony, `data/testimonies/<public-id>.json`. Field names and values are the `public` fields of the [data model](data-model.md), with `body` and `language` supplied by the selected approved revision. Absent optional fields are omitted, never written as `null`, so that "not given" is unambiguous. `revisions` is the public timeline ([Revision](data-model/Revision.md)): revision numbers, dates and summaries only, never superseded text. `body` comes from the latest approved public revision at the edition's snapshot instant ([Building and validating](#building-and-validating)). The record groups the revision's fields: [PublicIdentity](data-model/PublicIdentity.md) under `identity`, with `identity_mode` written as `mode`; [AuthorshipDisclosure](data-model/AuthorshipDisclosure.md) under `authorship`; and the remaining structured fields of [Revision](data-model/Revision.md) (`relationship_to_ai`, `ai_use_frequency`, `attitude`, `tools_used`, `prediction`, `prediction_horizon`) under `structured`. The JSON Schema is the authoritative mapping. `edition_id` is required in editions; the live data URL serves the same record without it ([identifiers](identifiers.md#data-urls)). There is no separate attribution field: attribution is `identity.mode` plus, for named and pseudonymous testimonies, `identity.display_name`. The `citation` string renders an anonymous testimony as "Anonymous".

```json
{
  "format_version": 0,
  "edition_id": "2027.0",
  "public_id": "184",
  "url": "https://theaiguestbook.org/testimonies/184",
  "language": "fr",
  "published_on": "2027-03-14",
  "edition_period": 2027,
  "licence": "CC-BY-4.0",
  "citation": "Anonymous, testimony 184, revision 2, The Artificial Intelligence Guestbook, 2027-05-02. https://theaiguestbook.org/testimonies/184 Time capsule 2027.0.",
  "body_format": "commonmark-0.31.2",
  "body": "Texte du témoignage...\n\nDeuxième paragraphe.",
  "revisions": [
    { "revision_number": 1, "live_on": "2027-03-14" },
    { "revision_number": 2, "live_on": "2027-05-02", "summary": "Corrected a date" }
  ],
  "identity": {
    "mode": "anonymous",
    "country": "FR"
  },
  "authorship": {
    "uses": ["editing-proofreading", "translation"],
    "partial": false,
    "provider": "...",
    "product": "..."
  },
  "structured": {
    "relationship_to_ai": ["user"],
    "ai_use_frequency": "often",
    "attitude": "mixed"
  }
}
```

The JSON Schema in `data/schema/testimony.schema.json` defines the record shape. The edition build additionally requires `edition_id`; the live record omits it. The example is not normative. The same schema validates both forms in the application's test suite ([Building and validating](#building-and-validating)).

## Index

`data/index.json` lists the metadata of every testimony in the edition: each entry is the testimony record without `body`, `body_format`, `revisions` and `citation`, ordered by public ID numerically, with `format_version` and `edition_id` once at the top. It carries no excerpt. The live `/data/testimonies.json` has the same shape without `edition_id`, for every currently eligible testimony ([identifiers](identifiers.md#data-urls)). `data/schema/index.schema.json` defines both.

## Plain-text rendering

`data/testimonies/<public-id>.txt` is the human-readable copy, independent of JSON:

```text
The Artificial Intelligence Guestbook
Testimony 184
https://theaiguestbook.org/testimonies/184

Published: 2027-03-14
Revised: 2027-05-02 (Corrected a date)
Language: fr
By: Anonymous
Country: FR
AI use: Editing and proofreading; translation (applies to the whole testimony)
Licence: CC BY 4.0

----

Texte du témoignage...

Deuxième paragraphe.

----

```

Labels in the plain-text and HTML renderings are in English, with the stable codes in parentheses, so that the codes stay interpretable without the schema.

Each testimony has a plain-text copy, and the static HTML index links to every included testimony. No whole-corpus text or PDF/A rendering is required in the first release.

## Withdrawal list

`data/withdrawals.json` lists every testimony withdrawn from any earlier edition or revision, up to this package's build date. The live service publishes the current list at `https://theaiguestbook.org/data/withdrawals.json` ([identifiers](identifiers.md#data-urls)).

```json
{
  "format_version": 0,
  "generated_on": "2028-02-01",
  "withdrawals": [
    { "public_id": "137", "editions": ["2027.0"] }
  ]
}
```

Nothing else is listed: no text, identity or reason ([deletion lifecycle](deletion-lifecycle.md#withdrawal-list-and-mirrors)). A tombstone page for each entry appears in the HTML rendering.

## Integrity and signature

1. The manifests and tag manifests follow RFC 8493, in SHA-512 (the BagIt default; domain research, section 4) and SHA-256.
2. `tagmanifest-sha512.txt` is signed with an OpenPGP detached signature (RFC 9580), which libraries and archives recognize widely. The signature proves that an edition was published by the holder of the project key and not altered since; it proves neither the truth of the testimonies nor the date of the edition. The SHA-512 of `tagmanifest-sha512.txt` is also published in the editions registry and the repository, which gives a check that needs no key. The places where the public key and its fingerprint are published are listed in [identifiers](identifiers.md#edition-signing-key). Key custody and succession belong to #33.
3. The project keeps a public registry of editions (`https://theaiguestbook.org/data/time-capsules.json`, also in the repository, defined by `archive/schema/registry.schema.json` and not included in the bags it describes; [identifiers](identifiers.md#data-urls)). For every revision ever published, including disabled and superseded ones, it lists the edition ID, build date and state, and the completed `tar.gz` file name, byte size and SHA-512 digest, together with the SHA-256 of each manifest. A mirror can then tell exactly which revision it holds, even after the project has deleted it. The completed download's digest lives outside the bag.

### Copies and fixity

1. Each current edition revision should exist in three copies at three separate sites. The planned locations include:
   - project hosting, which will serve downloads (ADR 0014);
   - an offline copy on a drive kept by the custodian at home. Editions hold public data only, so this copy needs no encryption; it is replaced, like the other copies, when a privacy revision supersedes it.

   The third site remains to be selected before the annual procedure can place three copies: an institutional deposit, or a second off-site provider. The VPS and backup provider are selected for implementation but their provisioning and deployed behavior must be verified before production use. Edition copies are not kept in the database backup storage (ADR 0015), which is object-locked. Local development may implement and test the selected interfaces without production credentials; those checks do not establish that the real services work.

   An institutional deposit is added as a further copy and a second custody when an agreement exists ([deferred decision](../proposals/README.md#deferred-decisions)). Copies are about retrievability in 50 years; the database backups (ADR 0015) are about restoring the service today, and are not edition copies.

   An institutional deposit must permit privacy revisions and removal of superseded packages under a signed agreement. A revocable deposit is preferred to an irrevocable gift. Repositories retaining DOI records or withdrawn captures do not meet that requirement for editions with personal data ([institutional-custodians research](../research/institutional-custodians.md)).

   One copy is not preservation: MySpace lost a decade of uploads in a migration without a second copy (archive-failures research, lesson 1).
2. Every copy is checked against the published digests yearly and after any migration, and the result is logged in `docs/operations/`.
3. A damaged copy is repaired only from a copy that matches the published digests. Manifests are never regenerated to fit a changed file.
4. Editions are downloadable in bulk, without login, CAPTCHA or per-item requests (archive-failures research, the Yahoo Groups case).

## Licence file

`data/LICENSE.txt` states, in plain language:

- testimonies and their public metadata are licensed CC BY 4.0 by their contributors, with the attribution in each record (ADR 0009);
- the licence of the compilation and the context material (CC BY 4.0, ADR 0016);
- that the project's name and logo are not licensed;
- that withdrawn testimonies are listed in `withdrawals.json`, and that mirror operators are asked to apply that list.

Include reference records, not copies of external sources ([ADR 0020](../decisions/0020-reference-shelf.md)).

## Provenance

`data/provenance.json` records:

- the edition ID;
- the build date;
- the commit of the application code and its Software Heritage identifier when available (domain research, section 3.5);
- the format version;
- the UTC date of the private snapshot instant, receipt cutoff and counts of testimonies and withdrawals. The exact instant remains operational data and is not exported ([data model time rules](data-model.md#time)).

It does not contain its own digest or any digest of a package that contains it. The manifests describe bag members; the external registry describes the final download.

It never records who moderated what.

## Building and validating

1. The exporter reads only through the domain layer and the public allow-list (ADR 0006; [data model](data-model.md#conventions)). Selection uses the public access rule at a recorded snapshot instant, the receipt cutoff, and the latest approved public revision. Pending edits do not block the build ([ADR 0033](../decisions/0033-freeze-editions-and-separate-privacy-corrections.md)). Freeze the selected records so later live changes cannot silently change the edition. Recheck for privacy or safety restrictions before publication.
2. Every testimony, index, withdrawal-list, context and reference JSON record is validated against its included schema. Resolve the context schema's authorship reference against the included testimony schema without a network request. Any failure stops the build.
3. The bag is validated with an independent BagIt implementation, not only the project's own code, for example the Library of Congress `bagit-python` library.
4. Read the canonical records back from the bag and check that they match the frozen selection. Do not require a second database importer or byte-identical regeneration after metadata changes.
5. Test the actual package against the object-specific publishable-field allow-list, eligibility and permitted transformations. Check source-to-output mappings and inspect structured records and human-readable renderings with representative private and ineligible sentinel values; non-publishable values must not enter any output. A field name alone is not proof of provenance: different objects can use the same name with different policies. Schema validation is necessary but does not by itself prove a value came from an eligible source.
6. Check that the static HTML works from the file system with no network access and that a person can read the plain-text files and schema documentation without the application.
7. The build is run manually by the custodian once a year, in two steps. On the server, a management command writes the unsigned bag, which contains public data only. On the custodian's own machine, the bag is validated, compressed and signed with the offline key. No private data reaches the custodian's machine, and the signing key never reaches the server.
8. Yearly drill: restore one edition from a copy into an empty directory, verify it, and read its records without the application. Record the result and elapsed time.

## First hosted edition readiness

Public collection does not require an edition to be hosted. Before collection the builder is verified in a private local rehearsal on invented data, including the validation and public-field checks above; the withdrawal-during-build rehearsal remains a launch requirement. A rehearsal is not published, served, registered or cited. Before a real edition, a rehearsal on production is allowed under [ADR 0027](../decisions/0027-environments-and-test-data.md); its output stays on production and is deleted once checked. A rehearsal output containing real testimony is a project-controlled copy: include it in the copy inventory, protect it from access, and delete or correct affected content under the deletion lifecycle. A pending withdrawal or restriction affecting the output blocks its use.

Before the first hosted edition is released, demonstrate the following with invented data and record the results without creating a production test edition:

1. A restriction or withdrawal during a build or before release prevents an affected package from being released. A release must recheck restrictions under the edition gate; an unsafe package stays unavailable.
2. A verified withdrawal or narrower privacy correction makes every affected hosted download unavailable immediately, including direct package URLs. An interruption or failed correction does not reopen it.
3. A privacy revision starts from the frozen predecessor, changes only authorized records and their derived renderings, and passes the validation, packaging and signing checks. The old project-controlled copies are replaced or removed, and the registry preserves superseded identifiers and digests. The operator path uses named actions, not handwritten production SQL.
4. The complete package can be independently validated and read, and the project-controlled copies and their correction path are accounted for. The published withdrawal list and mirror instructions remain available as specified.

These are release-readiness checks, not permission to use invented data in production or publish a rehearsal. They do not defer any live withdrawal, recovery or legal requirement. The first major edition retains its 2027-12-31 cutoff, and at least one rehearsal precedes it ([archival model](../constitution/archival-model.md)).

## Privacy revisions

1. A privacy revision is a new, complete bag, `Y.(n+1)`, following the [privacy revision rules](deletion-lifecycle.md#privacy-revisions-of-editions). Withdrawn testimonies appear as tombstones in `withdrawals.json` and the HTML rendering.
2. `Edition-Supersedes` names the previous revision. `CHANGELOG.txt` states the reason, which is "privacy correction", and the number of testimonies removed, never which ones.
3. Mark the superseded bag's entry in the editions registry `superseded`; deletion from hosting follows the [privacy revision rules](deletion-lifecycle.md#privacy-revisions-of-editions).
4. Design note: each revision is a separate bag rather than a version inside one OCFL object, as the domain research had suggested. OCFL treats existing versions as immutable, which conflicts with deleting withdrawn content from earlier versions. Separate bags plus the editions registry give the same verifiability without a purge procedure.

## Versioning of the format

1. `format_version` is an integer, present in `bag-info.txt` and in every JSON file.
2. Version 0 is unstable and may change until the rehearsal edition (#38). Version 1 is frozen at the first real edition (2027.0).
3. After version 1, any change to a record field or its schema requires a new format version. `schema/README.txt` lists changes between versions.
