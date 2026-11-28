# 0019. Context pages orient readers without becoming a knowledge archive

Status: Accepted (2026-11-28)

Issue: #36

## Context

Future readers need enough context to interpret the testimonies without depending on the live website. Building a general knowledge archive would duplicate specialist work and exceed what one custodian can maintain. Context therefore covers what helps readers understand the testimonies and their period, under the [editorial principles](../constitution/editorial-principles.md) and plan sections 16 and 17.

## Decision

1. Write selective, plain-language overviews that describe what was known, claimed, adopted or disputed at the time, with attribution. Do not use testimonies to adjudicate those debates. Point readers to specialist projects for depth. Aim for fewer than 4,000 words per page as an editorial target, not a validation rule.
2. The owner writes and reviews the pages, with AI assistance disclosed using the same [AI-use disclosure model](../specs/data-model/AuthorshipDisclosure.md) as testimonies. Publish English and French versions with human review, including for any machine-assisted translation. The pages are maintained as Markdown in the repository and licensed CC BY 4.0 ([ADR 0016](0016-project-licensing.md)).
3. Cite factual claims with simple numbered references to a bibliography on the page. Use full text citations: author or responsible organization, title, publication date when known, and a DOI or another stable identifier when available. A URL is useful but is not a substitute for identifying the source. Contemporary reporting can be cited with its date. Use the existing list of source texts; no separate citation database or mandatory link to the reference shelf.
4. Show publication and revision dates, a short revision history, and the period the page describes. The owner reviews all included pages before the annual edition is frozen, even when no changes are needed, and revisits a page sooner if an event makes it misleading. Record the review date separately from the last revision date. A review after the edition cutoff does not move the historical account beyond that cutoff. Freeze the reviewed pages together with their bibliographies and disclosures in the edition. If a live page can no longer be maintained, mark it as frozen and show its last revision date.
5. Keep the collection discoverable from an easy-to-find Context index on the website. Do not require links or structured relationships from individual testimonies to context pages. The initial page set is not fixed and can evolve without application changes; published slugs still follow the [identifier rules](../specs/identifiers.md#5-context-and-reference-identifiers).

## Consequences

The prototype may use stubs. Choosing and writing the initial pages and determining the editorial workflow remain content work for #36, not unresolved design decisions. Real editions must preserve enough context to orient readers offline.
