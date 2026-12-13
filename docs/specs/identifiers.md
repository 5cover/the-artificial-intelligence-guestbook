# Identifiers and permanent URLs

Issue: #15

Basis: plan sections 12, 14, 19, 22 and 33; [Archival model](../constitution/archival-model.md); [ADR 0006](../decisions/0006-archive-first-replaceable-application.md); [domain and persistence research](../research/domain-and-persistence.md#persistent-identifiers-and-url-stability).

Identifiers belong to the archive, not to the application. They must survive redesigns, re-implementations and changes of custodian. The domain is `theaiguestbook.org` ([ADR 0008](../decisions/0008-canonical-domain.md)).

## Testimony identifiers

Every testimony has two identifiers.

| Identifier | Assigned | Visibility | Purpose |
| --- | --- | --- | --- |
| Internal ID | When the testimony is first submitted | Private. Never in URLs, pages or exports. | Joins and references inside the operational store, independent of state ([founding plan: Internal objects the application should understand](../plans/main.md#internal-objects-the-application-should-understand)). |
| Public ID | When the testimony is first published | Public, permanent. | Permanent link, citation, archival records, tombstones. |

### Public ID syntax

- Allocate a positive decimal number in one sequence when a testimony is first published. Allocate atomically so concurrent publications never assign the same ID. Gaps are allowed; an ID is not a count of testimonies or submissions.
- The canonical spelling is ASCII digits matching `[1-9][0-9]*` in full, for example `184`. Serialize it as a string in the archive.
- Never reuse, change or reassign a public ID, including after withdrawal. A restore or reimplementation must not reassign any previously published ID.
- The number can reveal allocation order but does not encode the date, language or contributor. Unpublished and refused submissions do not get a public ID. Access checks, not ID entropy, protect non-public content ([ADR 0023](../decisions/0023-sequential-public-testimony-identifiers.md)).

### Exact matching

Accept only canonical ID spellings. Do not normalize or redirect variants such as `0184`, `+184` or `18-4`.

## URLs

| Resource | Permanent URL | Notes |
| --- | --- | --- |
| Testimony | `https://theaiguestbook.org/testimonies/<public-id>` | Language-neutral. This is the form used in citations and archives. |
| Testimony, localized interface | `https://theaiguestbook.org/<locale>/testimonies/<public-id>` | `<locale>` is `en` or `fr`, later more. Linked with `hreflang`. The neutral URL redirects (302, `Vary: Accept-Language`) to the visitor's preferred interface locale. |
| Edition | `https://theaiguestbook.org/time-capsules/<edition-id>` | See [Edition identifiers](#edition-identifiers). |
| Context document | `https://theaiguestbook.org/context/<slug>` | See [Context and reference identifiers](#context-and-reference-identifiers). |
| Reference record | `https://theaiguestbook.org/references/<slug>` | See [Context and reference identifiers](#context-and-reference-identifiers). |

Rules:

1. No slug, title or language of the testimony text appears in the canonical testimony path, because those can change.
2. URLs are never removed. Moved resources redirect permanently. Withdrawn testimonies become tombstones ([HTTP semantics by testimony state](#http-semantics-by-testimony-state)).
3. No technology-specific path elements (`.php`, `/app/`, `/api/v1/` for human pages) appear in permanent URLs.
4. The URL scheme is part of the archive specification. A re-implementation of the site must serve the same permanent URLs.

### Data URLs

Every public resource has a machine-readable form at a URL separate from the interface, so that programs and agents never need to parse the interface, and a re-implementation of the interface leaves them unchanged (ADR 0006).

| Resource | Data URL | Content |
| --- | --- | --- |
| Testimony | `https://theaiguestbook.org/data/testimonies/<public-id>.json` | The testimony record in the edition schema ([archive format](archive-format.md#testimony-record)), for the current revision, without `edition_id` |
| Testimony index | `https://theaiguestbook.org/data/testimonies.json` | The metadata of every currently eligible testimony, without body or excerpt ([archive format](archive-format.md#index)); it is not the edition's frozen `index.json` |
| Withdrawal list | `https://theaiguestbook.org/data/withdrawals.json` | As the edition's `withdrawals.json` ([archive format](archive-format.md#withdrawal-list)) |
| Editions registry | `https://theaiguestbook.org/data/time-capsules.json` | Every edition revision ever published, with its state and digests ([archive format](archive-format.md#integrity-and-signature)) |
| Edition packages | `https://theaiguestbook.org/data/time-capsules/<edition-id>/<file>` | The serialized package and its signature, available only while that revision is current and safe ([archive format](archive-format.md#serialization-for-download)) |
| Signing key | `https://theaiguestbook.org/data/signing-key.asc` | The OpenPGP public key that signs editions, ASCII-armoured, standalone ([Edition signing key](#edition-signing-key)) |
| Context document | `https://theaiguestbook.org/data/context/<slug>.<language>.json` | The document and its metadata, as in editions |
| Reference record | `https://theaiguestbook.org/data/references/<slug>.json` | As the edition's reference records |
| Schemas | `https://theaiguestbook.org/data/schema/<format-version>/<name>.schema.json` | The JSON Schemas, also the `$id` of each schema |

Rules:

1. The data layer stops at the resource. There are no URLs into individual fields and no query language. A program reads the record and takes what it needs.
2. Data URLs serve only `public` fields, through the same allow-list and exporter as the editions ([data model](data-model.md#field-classification)). They apply the live public access rule on every response; any deployed derivative is invalidated when content or eligibility changes ([deletion lifecycle](deletion-lifecycle.md), place 4).
3. A withdrawn testimony's data URL answers `410 Gone` with `{"public_id": "<public-id>", "status": "withdrawn"}`. Other testimonies that are ineligible for public access answer the same `404` as the interface ([HTTP semantics by testimony state](#http-semantics-by-testimony-state)).
4. Data URLs carry no version in the path. The format version is inside each document (`format_version`); a new format version publishes new schemas at a new schema URL.
5. Data URLs send `Access-Control-Allow-Origin: *`, so that browser-based tools can read them.
6. Interface pages point to their JSON data form with `<link rel="alternate">`.
7. A disabled or superseded edition download is unavailable, including through a direct package URL. Its registry entry and digests remain public with the state, but no stale cached package response may bypass the block.
8. The neutral testimony URL returns the same 404 or 410 as its localized forms for an ineligible or withdrawn testimony. It redirects to a localized page only while the testimony is eligible, so the permanent citation URL does not conceal a withdrawal behind a 302 response.

### Discovery for programs and agents

1. `/robots.txt` allows crawling of interface and data URLs, except private and authenticated paths.
2. `/llms.txt` is a short index of existing public context pages and data URLs. It contains nothing that a human reader cannot find in the same documentation and introduces no separate Markdown testimony copies.
3. The methodology page documents the data URLs for people too, with examples, so that the human and machine descriptions are the same text.

### Deep links

The permanent testimony URL and revision number are the supported citation targets. Paragraph anchors and quote-link tooling are deferred; a privacy correction must not depend on preserving a quote target.

## HTTP semantics by testimony state

| State | Response at the testimony URL |
| --- | --- |
| Never existed, submitted, awaiting edit, hidden by the contributor, or under active legal hold | `404 Not Found`, identical in every case, so that state or hold cannot be probed. A hidden testimony may become public again, so it does not answer 410. |
| Published with neither contributor hiding nor an active legal hold | `200 OK` under the [public access rule](data-model/Testimony.md#state-transitions) |
| Withdrawn | `410 Gone`, with a content-free tombstone page: the ID, the fact of withdrawal, and nothing that identifies the contributor or the content |

### Private author and moderation routes

- `/account/testimony/` resolves the testimony from the authenticated contributor's account, not from a URL identifier. This is the route for drafting, following moderation and editing after publication. Access remains subject to the testimony's state and any active legal hold.
- The private back office resolves review cases by an opaque case locator. Review and decision requests require moderator authorization every time. The locator is not a credential and does not belong in public exports or citations; its generation is an implementation detail, not inherited from the prototype.

## Edition identifiers

- Format: `<cutoff-year>.<revision>`, for example `2027.0` for the first edition with a cutoff of 2027-12-31, and `2027.1` for its first privacy revision.
- Revision `0` is the original release. Each later revision supersedes the earlier one for the copies the project controls.
- A rehearsal build uses the suffix `-rehearsal.<n>` inside its bag, for example `2026-rehearsal.1`, with the year of its cutoff, chosen at build time. A rehearsal is a test run of the builder: it is never published, served or registered, and its identifier is never cited ([ADR 0026](../decisions/0026-cumulative-editions-and-rehearsal-cutoff.md)).
- External deposit identifiers (for example Internet Archive items) derive from the edition ID: `the-ai-guestbook-2027.0`. They are chosen once and never renamed ([persistent-identifier research](../research/domain-and-persistence.md#identifier-scheme-for-entries)).

## Context and reference identifiers

- Context documents and reference shelf records use lowercase ASCII slugs (`[a-z0-9]+(-[a-z0-9]+)*`), for example `epoch-ai-models` ([founding plan: Reference shelf](../plans/main.md#reference-shelf)).
- A slug is permanent once published. A renamed document gets a redirect from its old slug. Slugs are never reused for a different subject.

## Citation

A testimony page and edition page offer a plain-text citation. The testimony record carries its plain-text form in `citation`.

Plain text:

```text
<attribution>, testimony <public-id>, revision <n>, The Artificial Intelligence Guestbook, <publication date of the revision, ISO 8601>. https://theaiguestbook.org/testimonies/<public-id>
```

Rules:

1. `<attribution>` is the display name as given for named and pseudonymous testimonies, and "Anonymous" for anonymous ones, never with other identifying metadata ([Testimony](data-model/Testimony.md)).
2. The revision number tells a reader whether the text they find is the one cited; superseded text is not kept ([Revision](data-model/Revision.md)).
3. When an edition is cited, the plain-text form ends with `Time capsule <edition-id>.` after a space.

## Edition signing key

Editions are signed with one OpenPGP key ([archive format](archive-format.md#integrity-and-signature)). A signature is only as trustworthy as the reader's copy of the public key, so the key is published in several independent places, and its fingerprint wherever the key itself cannot go.

| Place | What | Notes |
| --- | --- | --- |
| `https://theaiguestbook.org/data/signing-key.asc` | The public key, standalone | Data URL ([Data URLs](#data-urls)) |
| The website's page on verifying editions | The fingerprint, a link to the key, and verification instructions | Human-readable counterpart of the data URL |
| The repository, `keys/edition-signing-key.asc` | The public key | Versioned and mirrored with the repository, independent of the website |
| The repository documentation on editions | The fingerprint | |
| Each edition's `README.txt` and `README.fr.txt` | The fingerprint, and where to get the key | Inside the signed package, so it confirms the key but cannot establish it alone |
| The editions registry (`/data/time-capsules.json`) | The fingerprint of the key that signed each revision | Keeps old revisions verifiable after a key change |
| The keys.openpgp.org keyserver and a Web Key Directory for `contact@theaiguestbook.org` | The public key | Standard discovery for OpenPGP tools. The Web Key Directory is specified by the IETF Internet-Draft `draft-koch-openpgp-webkey-service`, not an RFC, and serves static files under `/.well-known/openpgpkey/`, a well-known URI path in the sense of RFC 8615. |

Rules:

1. A new key is announced in all these places, signed by the old key where it is still available, and the registry records which key signed each revision.
2. Key custody and succession belong to the succession arrangements (#33), like the backup key.
