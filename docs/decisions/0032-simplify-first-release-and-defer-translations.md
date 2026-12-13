# 0032. Keep the first release small and defer testimony translations

Status: Accepted (2026-12-13)

## Context

Each public derivative and separate workflow has to be reviewed, preserved and removed when necessary. The first release is maintained by one person. The founding plan requires readable editions and French and English contributor flows, but does not require the project to publish translations of testimonies immediately.

## Decision

The first release accepts original testimonies in any language and provides French and English interface, consent, notices and emails. It does not host translations of testimonies. The custodian must be able to review a submitted original safely before publication; an original they cannot assess remains private and receives an honest response, rather than being sent to an unapproved external service or left pending indefinitely. [ADR 0041](0041-review-unfamiliar-languages-locally.md) defines how: local machine translation for review, and an `unreviewable` outcome as the failsafe. Translation of project-authored context and interface text remains in scope.

Use one gzip BagIt edition containing canonical JSON and readable text, essential context, schema and documentation, a static HTML reading copy, checksums and a detached signature. Defer the second compression format, PDF/A, whole-corpus text copy, compression optimization and a mandatory independent implementation in another language. Validate the records against their schema, the bag with an independent validator, and its offline readability. Keep the small `llms.txt` index of existing public material.

The first edition has no CSV copies of its index, path inventory or withdrawal list. `index.json` and `withdrawals.json`, the per-testimony records and the offline HTML provide those functions. A separate `paths.csv` cannot accurately represent a temporarily hidden testimony as either publicly reachable or withdrawn. Reconsider a tabular export only when a demonstrated reader need outweighs the cost of building and correcting another derivative.

Live testimony pages and data use one authoritative public read boundary. Do not require separately generated live testimony files or reverse-proxy content caches at launch. Start discovery with chronology, search and a few useful combinable public filters. Keep a permanent URL and plain-text citation; defer the extra citation formats and quote-fragment anchors. Keep the testimony body prominent and optional metadata limited to fields that provide clear browsing or archival value.

Keep email verification, one pending candidate per testimony and an intake limit. Do not require proof-of-work or an explicit MX-record check at launch; reconsider them if observed abuse warrants the cost to contributors. Keep immediate contributor hiding and full testimony withdrawal on the site. Handle narrower privacy requests through a documented email and back-office procedure, without self-service controls for each field.

## Consequences

The [delivery roadmap](../roadmap.md) gives deferred capabilities a trigger and an interim path. Deferral of a UI does not defer a privacy right or a safe operator action. Before adding hosted translations, specify invalidation of the exact source revision and propagation through live pages, search, editions, withdrawals and secret purges.
