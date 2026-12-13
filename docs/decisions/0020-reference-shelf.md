# 0020. Build the reference shelf from reader needs

Status: Accepted (2026-11-28)

Issue: #37

## Context

The shelf is shared Further Reading for context pages, not a comprehensive directory and not a substitute for their bibliographies. A large initial catalogue would create recurring work before the project knows what readers need. The [reference shelf proposal](../proposals/reference-shelf.md) retains researched candidates, not an initial publication list.

## Decision

1. Add records as concrete reader needs arise during context writing or review. Link from the relevant context page when directing readers to further exploration. A source used only to support a claim stays in the bibliography. Do not add records just to fill categories or require testimony-to-record relationships.
2. Judge relevance case by case. Individual-led sources, temporary exhibitions and general-purpose resources such as arXiv or Common Crawl are eligible without a blanket inclusion or exclusion. Epoch AI's model database is a verified candidate under the same rule. The first prototype needs only example links to demonstrate the behavior.
3. Use the field names and format in the [data model](../specs/data-model/ReferenceRecord.md). Record the languages in which the external work is known to be available without using language as an eligibility criterion. Public interface localization is separate from the languages of the resource itself.
4. The first release contains metadata-only records, not local copies of external resources ([ADR 0032](0032-simplify-first-release-and-defer-translations.md)). A later snapshot capability requires a concrete preservation need and confirmed permission compatible with distributing the edition under its single CC BY 4.0 licence ([ADR 0016](0016-project-licensing.md)). Never make even a private copy under this feature with an incompatible licence.
5. Review the shelf annually as part of preparing the edition, checking availability, operator and licence changes. Record the results before freezing the edition.

## Consequences

The shelf can start small and grow with the context pages. Publishing initial records and carrying out verification remain work for #37; they are not design blockers.
