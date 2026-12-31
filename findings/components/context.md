# Context and reference component review

This is a nonbinding assessment of the current implementation, not authorization to change the specifications or application. The provisional freeze conclusion concerns the context and reference component only, not the rest of the archive.

## Contract and boundary

The binding [context model](../../docs/specs/data-model/ContextDocument.md), [reference model](../../docs/specs/data-model/ReferenceRecord.md), [archive format](../../docs/specs/archive-format.md), and [identifier rules](../../docs/specs/identifiers.md) require project-authored context versions and reference records in editions and at corresponding live data URLs. Context JSON, Markdown, HTML and text are to derive from the same source; human renderings include the bibliography, dates and disclosure. The selected context pages are reviewed for the edition period, with review dates separate from revision dates. References are metadata only, not copies of external works. Context and reference values can themselves contain personal data, so field names alone do not establish provenance or authorization.

The current implemented boundary is narrower. [Capture](../../app/archive_service/capture.py) accepts caller-supplied tuples of already authorized context and reference dictionaries, defaults both to empty, validates and stores them in a private candidate snapshot. [Record validation](../../app/archive_service/records.py) checks their JSON Schemas offline and rejects duplicate context `(slug, language)` pairs and reference slugs. [Bag building](../../app/archive_service/bag.py) writes their JSON and requires caller-supplied context Markdown, HTML and text; it compares Markdown with the body after normalization, but relies on the caller for rendering provenance. It copies schemas into the bag and checks generated records against their written forms. [Revision](../../app/archive_service/revision.py) copies the predecessor's context and references. No context or reference URL patterns appear in [the public routes](../../app/archive_service/urls.py); no source-record loader, context renderer or shelf implementation was found in the application and archive searches. Initial editorial content is separately tracked by ADRs 0019 and 0020 and its absence is not, by itself, a defect in the primitives.

## Findings

### Context revision consistency is not enforced

The context model requires the final history date to equal `updated_on`, and describes history as oldest first. The context schema checks only each entry's shape and [validation](../../app/archive_service/records.py) adds only uniqueness. A direct `validate_snapshot` probe accepted `updated_on` of `2027-01-01` with a final history date of `2026-01-01`. The candidate and bag can consequently preserve a self-contradictory revision history. The existing [record tests](../../app/archive_service/tests/test_records.py) contain no context history cases.

### Record schemas and validation accept values outside model types

The [model types](../../docs/specs/data-model.md#conceptual-types) require Gregorian dates, absolute HTTP(S) URLs and canonical-case BCP 47 tags. The [context schema](../../archive/schema/context.schema.json) and [reference schema](../../archive/schema/reference.schema.json) use a date-shaped pattern, a URL prefix, and a language-shaped pattern respectively; `FormatChecker` cannot add checks where those schemas declare no relevant format. A direct snapshot validation probe accepted `2027-99-99`, `https://`, and reference languages `en` and `EN`. The same type definitions require line fields without line breaks or surrounding whitespace and text in NFC without other control characters, conditions the schemas do not generally express. This affects both the offline validation gate and any consumer treating the schemas alone as complete domain validation. JSON Schema shape validation remains useful but does not establish all model semantics.

### Source authorization and rendering correspondence remain caller obligations

The archive format requires permitted source-to-output mappings, eligibility, and checks of actual human-readable output with representative sentinel values. `capture_edition` accepts dictionaries directly, while `build_bag` accepts arbitrary HTML and text strings and verifies only Markdown-to-body correspondence. The schema's closed properties reject extra keys, but permitted free-text fields can still contain an unauthorized value; a rendering can also disagree with the frozen source or omit the required bibliography, dates or disclosure. This is a real trust boundary in the existing primitives, not proof that an unauthorized value is presently exposed by a live route. No complete source selection, allow-list projection or end-to-end rendering check for these objects was found. The caller contract explicitly acknowledges this responsibility, but the reviewed implementation does not supply or verify it.

### Public access and edition content workflow are incomplete

The specified permanent context and reference pages, their data URLs, schema URLs, alternate links and context index are not present in the inspected URL configuration. The candidate capture defaults to no context or reference records, and the bag builder does not establish that edition-period pages were reviewed or that shelf records were verified. This is absent implementation, not evidence that an existing endpoint leaks data. The specifications do not require a fixed initial page set, and later external-resource snapshots are explicitly deferred by [ADR 0020](../../docs/decisions/0020-reference-shelf.md); neither should be mistaken for a missing first-release feature.

## Checks and limitations

`uv run --env-file .env --locked pytest app/archive_service/tests/test_records.py -q` exited 0 with 6 tests passed and 374 dependency deprecation warnings. It exercises testimony records and basic bag building, not context or reference records. A separate `PYTHONPATH=app uv run --env-file .env --locked python -c ...` probe exited 0 and confirmed acceptance of the invalid date, URL, language case and history example described above. An initial probe without `PYTHONPATH=app` exited 1 with `ModuleNotFoundError`; the corrected probe was used for the result. No database-backed tests, browser checks, deployed route checks, or independent end-to-end context edition build were run in this review. The live deployment and board status were not verified.

## Provisional freeze readiness

Not ready to freeze this component as a complete implementation of its current contracts. The offline schema registry and duplicate checks provide a starting boundary, but model semantics, source authorization, output correspondence, review selection and public delivery are not established end to end. This conclusion does not require adding deferred external snapshots or creating an arbitrary initial catalogue.
