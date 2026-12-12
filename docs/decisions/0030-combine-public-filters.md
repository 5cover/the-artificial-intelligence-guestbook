# 0030. Combine public filters and reduce identification risk before publication

Status: Accepted (2026-12-12)

Issue: #27

## Context

The website's public indexes and downloadable editions already expose the published fields. Blocking combinations in the browser adds friction but leaves the same details available outside the browsing interface. Ordinary details can identify a contributor in combination, even without a name ([privacy research](../research/privacy-failures.md#ranked-lessons)).

## Decision

Allow offered filters to combine with each other and with search, using only approved public data. Offer filters for their browsing value, not just because a public field exists. Do not treat a result-size threshold or hiding a filter as a substitute for limiting what is published.

Keep account linkage private and explain that publishing without a name does not guarantee that nobody will recognize the contributor. Review the testimony and its public metadata together before approving anonymous and pseudonymous contributions. When identifying details undermine the chosen publication mode, ask the contributor to omit or generalize them before publication.

## Consequences

[Privacy assumption 7](../constitution/privacy-assumptions.md#principles) and the [editorial principles](../constitution/editorial-principles.md#presentation) replace the filter ban with publication-time safeguards. The [browsing specification](../specs/browsing-and-filters.md#where-privacy-is-decided) defines those safeguards for the site and archive. The older filter-threshold suggestions in the privacy research remain historical recommendations, not requirements.
