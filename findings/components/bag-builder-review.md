# Bag builder review

This is a nonbinding assessment of the unsigned bag builder, not approval of a release or changes to binding documents. The review concerns [`bag.py`](../../app/archive_service/bag.py), its record validator and focused tests, against the [archive format](../../docs/specs/archive-format.md) and [ADR 0033](../../docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md). The archive format is version 0 and unstable. The public Project was accessible during this review; its metadata does not establish implementation completion.

## Findings

### High: the material boundary admits unverified content and provenance

`EditionMaterial.rendered_files` is caller-supplied text. `build_bag` checks exact file names and compares only context Markdown with its corresponding record; it accepts arbitrary content for testimony text and HTML, tombstone HTML, the HTML index, documentation, licence and `provenance.json`. The focused test successfully builds a bag with `provenance.json` set to `{}` and minimal placeholder documentation and HTML. The archive format requires provenance fields and counts, specific coverage and licence statements, faithful human-readable copies, a linked offline HTML index, content-free tombstones, and only eligible, publishable material. A valid BagIt checksum does not establish any of these properties or show that a rendering came from the frozen source. This includes the risk of a withdrawn or private sentinel in a human-readable file despite valid structured records.

The builder explicitly delegates eligibility and permitted provenance to its caller, and no other application use of `build_bag` was found by a search of `app/`. This is an incomplete end-to-end boundary, not evidence that a caller has violated its documented obligation. Before release, implement or connect source-controlled renderers and provenance construction and test the actual package against object-specific field policies, eligibility, transformations and private/ineligible sentinels. Validate offline navigation and human readability as required. Do not treat file presence or schema validation as proof of those checks.

### High: frozen records and bag are not yet a complete edition workflow

`FrozenRecords` is a frozen dataclass, but its nested dictionaries remain mutable; `EditionMaterial` also holds a mutable renderings dictionary. The builder validates, serializes and reads records in separate operations and does not capture an isolated snapshot itself. Concurrent mutation can therefore make outputs disagree or bypass the intended validated source. Nor does this component obtain a coherent domain snapshot, check release-time restrictions, establish revision-specific predecessor membership, or carry out the offline signing and serialization workflow. The format and ADR require these at their respective stages. These are missing integration guarantees, not a claim that the unsigned builder should sign or publish.

Establish and own an immutable or isolated snapshot at the capture boundary, ensure all renderings derive from that same snapshot, and test mutation and restriction interleavings through the eventual orchestration. Keep signing, independent validation of the final package, release gating and privacy revision comparison explicit in their proper stages.

### Medium: revision metadata is not checked against the edition

The builder enforces the annual cutoff date and requires `built_on` after it, but accepts any `supersedes` string or `None`, including for a privacy revision. It uses that value directly in `Edition-Supersedes`, and accepts an arbitrary changelog. The format requires a privacy revision to identify its predecessor and describe the privacy correction and number removed without identifying people; ADR 0033 requires it to start from the frozen predecessor and change only authorized records and derived renderings. The builder alone cannot verify the latter without predecessor data. Integrate predecessor-aware validation and a controlled changelog at the revision workflow boundary; reject inconsistent revision metadata before release.

### Medium: a successful build does not prove complete format conformance

The builder uses `bagit.make_bag` with SHA-512 and SHA-256, calls `bagit.Bag.validate`, and checks generated canonical files after packaging. These are useful fixity and read-back checks. They use the same BagIt library for creation and validation and do not establish that the released, signed and compressed package is independently validated. They also do not validate or parse `provenance.json`, even though the archive format requires `format_version` in every JSON file. The focused test checks a SHA-512 manifest exists but does not check all four manifests, their coverage, final signature, compressed serialization or offline reading. A separately implemented final-package validation must cover the required checks and actual published artifact. The unsigned bag's lack of a signature is intentional at this stage.

### Medium: schema validation and included schemas are read separately

`validate_snapshot` loads schema files and validates the input; `build_bag` later reads those paths again for inclusion. If schema files change between these reads, the included schema can differ from the one used for validation. The read-back comparison confirms only that the second copy was written unchanged, not that records validate against it. Load one stable schema set, validate against that exact set and include it, or revalidate against the actual included schema files before accepting the bag. Preserve offline resolution of the context schema's reference to the testimony schema.

## Sound aspects and limits

The builder rejects an existing destination, cleans up the directory it created on failure, validates record shapes and common duplicate/overlap conditions, produces an index ordered numerically, checks context Markdown against its canonical body, and reads generated records and schemas back after bagging. It requests both checksum algorithms and does not represent its output as signed or public. The record validator explicitly disclaims proving eligibility or field provenance. These safeguards are useful but do not close the findings above.

## Checks

`uv run --locked pytest app/archive_service/tests/test_records.py -q` exited 0: 27 passed, with 374 BagIt dependency deprecation warnings. This tests the focused record and bag scenarios, not a production snapshot, release workflow, independent final-package validation, private-data provenance, offline usability, signing, or the built downloadable archive. No configured database was accessed. The conclusions above also rest on source and contract reading and a search for application callers, not on execution of those untested workflows.
