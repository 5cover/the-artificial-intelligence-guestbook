# Offline archive component review

Nonbinding independent assessment, 2026-12-31. Disposition recommendations do not authorize fixes or specification changes. This review addresses the offline archive core, not the database capture or publication adapter.

## Scope and evidence

{read: ../../app/archive_service/records.py, ../../app/archive_service/bag.py, ../../app/archive_service/revision.py, ../../archive/schema/}
Reviewed `FrozenRecords`, `index_entry`, `validate_snapshot`, `EditionMaterial`, `build_bag`, `PrivacyCorrection`, `revise_snapshot`, and all six JSON Schema draft 2020-12 files. The registry schema is an external publication contract, not one of the five schemas validated by the offline builder. Database capture, public projection, consumers and hosted-download enforcement were deliberately not inspected. No prior implementation reasoning, reconciliation report or other agent findings informed this review.

{read: ../../docs/specs/archive-format.md, ../../docs/specs/data-model.md, ../../docs/specs/data-model/Edition.md, ../../docs/specs/data-model/Revision.md, ../../docs/specs/data-model/ContextDocument.md, ../../docs/specs/data-model/ReferenceRecord.md, ../../docs/specs/identifiers.md, ../../docs/specs/deletion-lifecycle.md, ../../docs/specs/invariants.md, ../../docs/decisions/0026-cumulative-editions-and-rehearsal-cutoff.md, ../../docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md}
Requirements were read independently of code behavior. Invariant I10 requires privacy-only package replacement and frozen membership; invariant I14 requires exports free of private fields, secrets and account data. Structure checks alone cannot prove either complete cross-component invariant. README progress guidance was read; public Project status is handled by the coordinating review and is not independently verified here.

{verified: uv run --locked pytest app/archive_service/tests/test_records.py app/archive_service/tests/test_revision.py -q}
Exit 0: eight existing tests passed in the installed environment. BagIt emitted 202 deprecation warnings. Coverage includes numeric indexing, rejection of an unknown private field, duplicate testimony IDs, edition mismatch, a successful unsigned bag, overwrite refusal, withdrawal versus omission, replacement, prior-purged withdrawal content, and some invalid revision requests. This is not a full-suite result.

{verified: uv run --locked python ignore/archive-review/probe.py}
Exit 0: synthetic probes exercised a semantically invalid but BagIt-valid package and injected builder failure cleanup. The inspectable script is `ignore/archive-review/probe.py`; observations are `ignore/out/archive-review/probes.json`; the synthetic bag is `ignore/out/archive-review/semantic-invalid-bag`. These observations demonstrate current behavior, not passing requirement-conformance tests. No production data was used.

## Actual contracts and effects

{read: ../../app/archive_service/records.py, ../../app/archive_service/bag.py, ../../app/archive_service/revision.py}

Surface|Actual contract|Effects and failure behavior
-|-|-
`FrozenRecords`|Caller supplies authorized public records captured coherently, an edition ID and a global withdrawal list; context and references are optional tuples.|Frozen dataclass attributes do not make nested dictionaries immutable. Construction performs no validation.
`index_entry`|Caller supplies an already validated eligible public record. Selects nine named metadata fields.|Returns a new dictionary with deep-copied selected values. Does not validate independently.
`validate_snapshot`|Loads and checks five local schemas, registers their identifiers, validates records and index, checks edition equality, duplicate testimony/withdrawal/context/reference IDs, and testimony/withdrawal disjointness.|Reads schema files, returns a numerically ordered index, writes no files and does not intentionally mutate supplied records. Raises schema, JSON, filesystem or explicit value errors. Does not establish eligibility, authorization, privacy provenance, complete withdrawal membership or most semantic relationships.
`build_bag`|Requires an after-cutoff build date, a year-end production cutoff, exact required rendering filenames, matching context Markdown and validated structured records.|Deep-copies material, generates JSON and included schemas, writes a new directory, creates SHA-512/SHA-256 manifests and tag manifests, validates through BagIt, then reads generated files back and revalidates against the included schemas. Returns the destination only on success. Never signs, compresses, publishes or records release membership.
`revise_snapshot`|Requires a validated production predecessor, its immediate successor ID and explicit corrections. Withdrawal requires predecessor membership in supplied affected editions; omission/replacement require an existing target.|Deep-copies output records, withdrawal list, context and references; updates untouched testimony edition/citation and global list date. Does not read live data, refresh unrelated bodies, authorize corrections, remove hosted bytes or activate a release. Validation failure returns nothing and does not intentionally mutate inputs.

{verified: existing offline tests and ignore/archive-review/probe.py}
Existing destinations survive the overwrite attempt. Injecting `RuntimeError` in `bagit.make_bag` removed the newly created destination. The replacement probe left both predecessor and replacement inputs unchanged. These checks do not prove cleanup after a process kill, power loss, concurrent directory mutation or a cleanup filesystem failure. Destination creation itself occurs before the cleanup handler, so its failure does not remove a preexisting directory.

{read: ../../app/archive_service/bag.py}
The cleanup handler catches `BaseException` and invokes `shutil.rmtree`; a cleanup failure can replace the original exception. The builder does not set restrictive directory permissions, so the docstring's "private directory" depends on its parent location and process permissions. No filesystem permission guarantee was executed. This is an unsigned construction stage, not an atomic publication mechanism.

## Findings

### ARC-05: BagIt validity is not semantic package acceptance

{verified: ignore/archive-review/probe.py malformed_provenance_network_html_wrong_supersedes}
Severity: medium integration-completion gap, not an authority check promised by the low-level builder. A synthetic package with non-JSON `provenance.json`, unrelated placeholder documentation, a network-loaded script in testimony HTML passed `build_bag` and independent BagIt validation. Presence and exact filenames are checked, but their meaning is not; canonical readback covers the generated records and schemas, not these supplied renderings and documents.

{read: ../../app/archive_service/bag.py, ../../docs/specs/archive-format.md, ../../docs/specs/invariants.md}
The builder explicitly trusts the caller to supply renderings from permitted frozen sources. Preserve that division rather than pretending schema validation can prove privacy authorization. Before acceptance, the composition that constructs `EditionMaterial` needs actual-package checks for object-specific permitted provenance and private/ineligible sentinel absence, truthful README/licence/changelog/schema documentation, valid intrinsic provenance, predecessor content agreement, content-free tombstones, consistent human renderings, and no-network static reading. The scoped offline tests demonstrate none of these complete acceptance conditions. Their existence elsewhere was not inspected. No visual or offline-browser usability claim is made.

## Dependencies and execution bounds

{verified: uv run --locked python importlib.metadata and inspect.signature checks}
Installed versions are `bagit 1.9.0`, `jsonschema 4.26.0`, and `referencing 0.37.0`. `Bag.validate` defaults to one process. `Registry` defaults to a fail-to-retrieve callback rather than a network retriever. The project declares BagIt and jsonschema directly; referencing is an imported, locked transitive dependency. No dependencies were installed or changed.

{read: ../../app/archive_service/records.py, ../../app/archive_service/bag.py, ../../app/archive_service/revision.py, ../../pyproject.toml, ../../uv.lock}
The core uses standard JSON, filesystem, normalization and copy operations plus those installed libraries. The schema registry supplies the included testimony/context cross-reference locally. There are no database imports, remote client calls or retry loops in these three modules. Construction uses one BagIt worker; the tested validation default also uses one. Work scales with supplied record count and bytes, numeric index sorting and filesystem hashing, not a hidden live-data scan.

{inferred: read implementation and schemas}
There is no explicit corpus/file byte limit, deadline, streaming interface or aggregate memory bound. Snapshots, projected metadata and rendered/generated strings reside in memory; privacy revision deep-copies content. Individual testimony body length is bounded by schema, but total testimonies, context bytes, rendering bytes and several other values are not. These limits need an operational size envelope before a real annual run, not speculative optimization. This review measured no production workload, throughput, maximum memory or crash recovery behavior. Numeric sorting converts unrestricted public-ID strings to Python integers; extremely long schema-valid IDs may therefore hit interpreter conversion limits, which was not executed here.

## Disposition and provisional freeze readiness

{inferred: verified existing offline tests and synthetic probes; read offline code and governing requirements}

Unit|Disposition|Reason and completion boundary
-|-|-
Offline record/index validation|Retain and complete|Small database-independent contract with explicit field selection and useful duplicate/edition checks. Complete remaining semantic constraints and respect caller-owned snapshot inputs.
Unsigned BagIt construction|Retain and complete|Uses an established implementation, dual manifests, refusal to overwrite and canonical readback. Establish semantic acceptance at its composition boundary.
Privacy revision derivation|Retain and complete|Starts from frozen data, deep-copies, distinguishes withdrawal from narrower correction and avoids live refresh. Complete cross-component predecessor/output acceptance.
Archive schemas|Retain and complete before format freeze|Draft is declared and records are closed against unknown fields. Align value/relationship checks with the conceptual model before treating version 0 as stable.

{inferred: read I10/I14 and verified bounded offline checks}
Provisional freeze readiness: not ready to freeze the complete archive contract or declare either invariant satisfied. I10's local derivation behavior has positive evidence, but durable membership recording, release restrictions, predecessor comparison across the full package and activation are outside this review. I14's schema allow-list has positive evidence, but value provenance, eligibility, safe human outputs and publication-time rechecks remain caller/integration responsibilities, not proved by these offline tests. Signing, reproducible tar/gzip serialization, registry publication and a restoration drill are subsequent stages, intentionally absent from this unsigned core rather than defects in these function contracts.

## Changes and limits

{verified: authored review artifacts}
Added this nonbinding review, a transient synthetic probe and its inspectable output, and a structured result under `ignore/out/archive-review.json`. No runtime implementation, schema, binding document or persistent test was changed. No commit was made. The review paused when the coordinator reported unexpected document deletions and resumed after the coordinator relayed owner confirmation that they were intentional.

{unverified}
Not checked: database adapters, projection provenance, consumers, full suite, hostile-schema replacement, concurrency, live service behavior, large-corpus runs, release signing/serialization, hosted removal, browser rendering and actual offline restoration. The component disposition is a recommendation, not an accepted architecture decision or authorization to implement fixes.
