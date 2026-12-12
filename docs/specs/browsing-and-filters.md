# Browsing, search and filters

Issue: #27

Basis: [founding plan: Browsing](../plans/main.md#browsing); [editorial principles](../constitution/editorial-principles.md#presentation); [privacy assumptions](../constitution/privacy-assumptions.md#principles), item 7; [ADR 0030](../decisions/0030-combine-public-filters.md); [data model](data-model.md); [privacy research](../research/privacy-failures.md#ranked-lessons).

Visitors choose what to look for: chronological browsing, full-text search and filters. There is no ranking, recommendation, "related testimonies" or personalized feed (editorial principles, "Presentation" 1). Anonymity fails through combinations of ordinary attributes (privacy research, lessons 1 and 2). Because every public field is published in the index, that risk is handled by what is published, not by the filters.

## Browsing

1. The default listing shows testimonies eligible under the [public access rule](data-model/Testimony.md#state-transitions), newest first. Each item shows:
   - an excerpt;
   - the original language;
   - the publication date, to the day (the testimony page shows the day anyway, so a coarser listing date would protect nothing);
   - the attribution chosen by the contributor;
   - labels for any available translations.
2. Order: by publication day, ties broken by public ID, never by submission order or any hidden score (R27.7).
3. Pagination is by page number. There is no infinite scroll, so pages stay citable and archivable.
4. The testimony page shows the publication day, for citation, but never a time of day.

## Full-text search

1. PostgreSQL full-text search over the current public text and the published translations ([data model](data-model.md#search)). The `french` and `english` configurations are used for those languages, `simple` for others.
2. Matching is by the search engine's ranking within the results only. There is no popularity or engagement signal.
3. No autocomplete or suggestions drawn from testimony text.
4. Name search covers only display names that contributors chose to publish (R27.8). Nothing links an anonymous or pseudonymous testimony to an account or to other testimonies.
5. Search queries are not logged with any identifier. Search is rate-limited like other dynamic endpoints ([threat model](threat-model.md#availability-and-abuse-at-scale)).

## Filters

Filters let readers combine fields that are already public on testimony pages and in the public indexes (`/data/testimonies.json` and each edition's `index.json`). In-site filters make combinations easier to find, but hiding rare values or counts there does not remove the underlying information. Privacy is decided before publication ([Where privacy is decided](#where-privacy-is-decided)).

### Filters offered

Offer filters that help readers explore the published collection. The candidates are original language, translation language, country, activity domain, relationship to AI, organization type, age range, self-described AI use, self-described attitude, AI-use disclosure categories, and edition period. A public field does not need a filter just because it has a controlled vocabulary. Free-text fields (profession, organization, region, and the `_note` fields) are reached through full-text search, not filters.

1. A filter value with no matching testimony is not offered. There is no other threshold.
2. Filters combine freely with each other and with a search query.
3. Counts may be shown.
4. Nothing is ever derived or filtered that the contributor did not state, in particular no inferred special-category data ([legal research on special-category data](../research/legal-landscape.md#special-category-data-art-9)).
5. A region filter is a deferred decision, to reconsider once enough testimonies give a region ([proposals README](../proposals/README.md), deferred decisions).

### Search engines and archiving

1. Filter and search result pages carry `noindex`, so that combinations are not crawled or archived as pages of their own. Testimony pages and the plain chronological listing are indexable.
2. Filter URLs use stable, readable parameters, but are not permanent URLs ([identifiers](identifiers.md)).

## Where privacy is decided

The interface cannot protect a combination of fields that the archive publishes. Protection comes from what is published and how the contributor is asked:

- every identity field is optional, and empty by default;
- the form explains that details in the testimony and its public metadata can identify someone in combination, even without a name ([privacy research](../research/privacy-failures.md#ranked-lessons));
- before approving an anonymous or pseudonymous testimony or edit, consider the text and metadata together. If the combination is too identifying for that publication mode, ask the contributor to omit or generalize the detail before approving it; do not edit their text on their behalf;
- under-16 contributors' testimonies publish no age, link, organization, organization type or accompanying note, or region ([PublicIdentity](data-model/PublicIdentity.md));
- a field too identifying to publish should not be public at all; hiding it from filters would not help.

## Editions

1. Editions contain each testimony's public fields as published (archive format).
2. `index.csv` and `index.json` list testimonies with their public fields. Aggregate statistics, if added, are computed from the same public data.
