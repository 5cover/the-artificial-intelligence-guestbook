# 0016. Licences for the project's own material and for editions

Status: Accepted (2026-11-19)

Issue: #43

## Context

[ADR 0009](0009-testimony-licensing.md) licensed testimonies under CC BY 4.0 but left the project's other materials open. A single MIT repository licence would also cover `docs/`, although editions must be redistributable with their context and reference material. Using CC BY 4.0 across the edition's text and compilation lets mirrors and institutions redistribute a complete edition under one licence. CC BY-SA would impose downstream share-alike conditions on material mixed with CC BY testimonies; all rights reserved would block the intended redistribution of project-authored context. MIT remains appropriate for code because the application is replaceable. Distinctive marks and illustrations remain separate from both grants.

## Decision

1. **Code:** MIT.
2. **Documentation, context documents and reference records:** CC BY 4.0, including the plan and the constitution.
3. **Website design:** templates and CSS are code, under MIT. A distinctive logo or illustrations, if any, are all rights reserved. The project's name and logo are not licensed for use as identifiers of another project.
4. **Future project translations of testimonies:** If the deferred capability is introduced, use CC BY 4.0 and credit the original contributor (per their chosen identity) and the translator (a person, "the project", or the named machine system). No such translations are hosted in the first release ([ADR 0032](0032-simplify-first-release-and-defer-translations.md)).
5. **Editions as compilations:** CC BY 4.0 for the edition as a whole, including the sui generis database right (CC BY 4.0 sections 1 and 4).

The REUSE specification is not adopted; the licence files and README state the current split without file-level metadata.

## Consequences

- `LICENSE` stays MIT; `LICENSE-docs` carries the CC BY 4.0 legal code for `docs/`; the README states which licence covers what.
- Each first-release edition's `data/LICENSE.txt` states one licence, CC BY 4.0, for the compilation, the testimonies and the context material, and excludes the name and logo ([archive format](../specs/archive-format.md#licence-file)).
- Anyone may republish the plan and the constitution with attribution.
