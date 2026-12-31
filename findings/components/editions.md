# Edition capture and activation review

{read: app/archive_service/capture.py; app/privacy_service/operations.py; app/privacy_service/models.py; docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md; docs/specs/concurrency.md; docs/specs/archive-format.md} This independent component review covers capture, membership, activation and the boundary with privacy operations. It does not certify the bag builder, signature infrastructure, registry, hosting or the entire set of writers. Findings are nonbinding and do not authorize fixes.

## Actual contract and boundaries

{read: app/archive_service/capture.py; app/archive_service/records.py; app/archive_service/projection.py} `capture_edition` accepts an edition identifier, schema directory and caller-provided context and references. After the year-end UTC cutoff, it takes a durable database transaction and gate row 1, reads eligible public-view IDs and approved revisions, validates public records and writes a candidate with frozen JSON and membership in the same transaction. The gate is held until commit. Validation checks schema and duplicate identifiers, not context or reference authority. The caller owns that authorization. The capture returns a database ID, not a package or permission to serve one.

{read: app/privacy_service/operations.py; app/privacy_service/models.py} Activation locks the same gate and release row, requires candidate state, a lowercase 128-character hexadecimal digest and nonempty path, and rechecks every membership against current testimony state, revision pointer, hold, hiding and blocked withdrawal requests. It invokes caller-supplied artifact verification and independent release-recording callbacks within the database transaction before changing state to published. Callback effects are outside database rollback; the documented receipt is a reservation, not proof of commit. Verification of a withdrawal blocks published releases containing that testimony under the gate. Erasure removes its content from stored frozen snapshots; it does not itself produce a successor package.

## Findings

### Freeze does not use the specified snapshot or record its instant

{read: app/archive_service/capture.py:42; docs/specs/concurrency.md; docs/specs/archive-format.md; docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md} Capture explicitly selects read committed, performs several queries, and writes within the transaction. The specification instead requires a read-only repeatable-read freeze and a recorded snapshot instant. The shared gate can stabilize reads only if every relevant writer obeys its contract, including all changes affecting projections, membership and withdrawal history; this is a broader assumption than database snapshot isolation. Neither release nor frozen JSON stores the instant. Consequently the required instant cannot be recovered from the candidate and the specified consistency mechanism is not implemented. The waiting-protection test demonstrates one gate ordering, not universal writer coverage.

### Activation does not bind verified bytes to frozen membership

{read: app/privacy_service/operations.py:452; app/privacy_service/models.py:10; app/archive_service/bag.py} Activation passes only edition ID, digest and path to caller callbacks; it neither checks that the package is derived from `frozen_snapshot` nor compares package membership to the rows it checks. An empty membership passes the loop. A validly signed and digested package containing extra or different testimony can therefore be activated if the caller's verifier checks only the documented artifact properties. This is a trust boundary, not evidence that a particular deployment has served such a package. I10 membership and I1 eligibility cannot be established end to end by this operation alone. Context and references similarly depend on external provenance checks.

### Privacy revision and download protection are not integrated here

{read: app/archive_service/revision.py; app/privacy_service/operations.py:195; app/privacy_service/models.py; docs/specs/invariants.md; docs/decisions/0044-no-shared-cache-and-per-request-downloads.md} A pure snapshot revision helper exists, but the inspected capture and activation path provides no predecessor/successor transaction, authorized-difference validation tied to persisted membership, registry supersession or per-request package delivery gate. The release model has no predecessor relation. Blocking changes database state, but no package-serving endpoint was found in the inspected application URL and archive/privacy code. Therefore I11's direct-URL guarantee and ADR 0033's immediate hosted disabling remain unverified, not established by the state transition. Storage access and any external registry must enforce the same restriction; direct static hosting would bypass the database state.

### Ordinary later approval can prevent frozen candidate release

{read: app/privacy_service/operations.py:480; docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md} Activation requires the current archived revision to equal the frozen member revision. If an ordinary edit is approved after capture, the otherwise safe frozen version is refused even without a new privacy or safety restriction. This prevents silent content substitution, but makes publication depend on live editorial activity and can force a rebuild, contrary to the intended stable snapshot separation unless such refusal is explicitly required elsewhere. A security restriction must still prevent release; ordinary revision advancement is not itself proof of one.

### Rehearsal and snapshot metadata are not represented by this capture interface

{read: app/archive_service/capture.py:48; docs/decisions/0026-cumulative-editions-and-rehearsal-cutoff.md} Capture always calculates 31 December from the first four identifier characters, rejects a not-yet-passed year end, and creates a persisted candidate. ADR 0026 requires arbitrary past rehearsal cutoffs and no Edition record, registration or publication. There may be a separate rehearsal orchestration, but this capture interface cannot itself provide the required rehearsal behavior. The caller-supplied cutoff in the bag builder is not tied to capture's selection metadata.

## Security and ownership

{read: app/privacy_service/operations.py; app/archive_service/capture.py; app/archive_service/records.py} The gate and transaction provide a fail-closed database boundary when all participating writers use it, and callback exceptions roll back the published state. They cannot roll back independent journal or artifact effects, guarantee immutable package bytes after verification, establish safe storage permissions, or prevent unauthorized direct serving. These are integration obligations. Membership is owned by capture at creation; the model does not itself make membership, state or frozen JSON immutable. Erasure deliberately removes stored personal payload, so a privacy successor cannot assume that the predecessor JSON remains intact after erasure.

## Checks and provisional readiness

{verified: uv run --locked --env-file .env pytest app/archive_service/tests/test_capture.py app/privacy_service/tests/test_operations.py app/privacy_service/tests/test_parental.py -q} The command exited 0 with 25 passed in 4.38 seconds. It exercises capture, one waiting restriction race, privacy activation and parental operations. It does not prove arbitrary writer interleavings, artifact-to-membership equivalence, real signature verification, registry publication, direct download gating, privacy-successor integration or rehearsal operation.

{verified: gh project view 23 --owner 5cover --format json} The public project was accessible; this command inspected project metadata, not item-level status.

{inferred: findings above, read and targeted tests verified} Provisional freeze readiness: not ready for an end-to-end edition release. The consistency contract, recorded snapshot instant, artifact/membership binding, privacy revision and serving boundaries require resolution or demonstrated integration. This is a component assessment, not an instruction to change binding documents or runtime behavior.
