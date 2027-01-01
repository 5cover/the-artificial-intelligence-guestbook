# Publication protection and capture coordination

## Scope and current disposition

{read: ../../docs/memory/component-ownership-baseline.md; ../../docs/specs/concurrency.md; ../../docs/specs/deletion-lifecycle.md; ../../docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md}
The owner selected lifecycle ownership of exact publication-protection identities. This investigation traces the existing gate, withdrawal, parental withdrawal, public view, edition capture and recovery boundaries. It does not claim that protection, journal coordination or the application baseline is frozen. The existing configured database was not migrated or reset.

## Reproduced shared-gate serialization

{verified: uv run --locked --env-file .env pytest ignore/protection-boundary/test_gate_progress.py -q --tb=short}
One two-connection test passed. It paused an actual first-testimony approval in its reservation callback after the approval acquired `EditionGate` row 1. A second connection attempted approval of a different testimony with a 500 ms PostgreSQL lock timeout and received the expected lock-timeout error; the first approval then completed. This demonstrates that the existing shared gate prevents unrelated approval progress under those conditions. It does not prove a deadlock or characterize every possible operation. The disposable reproduction is retained under `ignore/protection-boundary/`.

{read: ../../app/core/operations.py; ../../app/core/moderation.py; ../../app/privacy_service/operations.py; ../../app/privacy_service/parental.py; ../../app/archive_service/views.py; ../../app/guestbook/parental_expiry.py}
The gate still serializes lifecycle, protective, edition and several read paths. Removing it from only one writer would invalidate assumptions made by the remaining paths. A complete replacement must coordinate the lock order and public reads, not merely change the name or location of the blocking flag.

## Independent capture prerequisite

{read: ../../app/archive_service/capture.py}
The working implementation now separates a read-only repeatable-read capture from a second, durable handoff transaction. The first transaction captures records, membership facts and the withdrawal list from one PostgreSQL MVCC snapshot. The second takes the existing edition gate and rechecks, per testimony, its public ID, exact archived revision and consent path, as well as current public eligibility and the captured withdrawal list. A mismatch refuses the handoff before creating a candidate. Candidate and membership writes commit or roll back together. The existing gate remains a prerequisite: all writers affecting these facts must still respect it until the replacement coordination protocol is implemented.

{verified: uv run --locked --env-file .env pytest app/archive_service/tests/test_capture.py -q --tb=short; uv run --locked ruff check app/archive_service/capture.py app/archive_service/tests/test_capture.py; uv run --locked mypy}
The targeted suite exited 0 with 17 passed. It verifies the PostgreSQL transaction's reported `repeatable read` isolation and read-only setting; protection committing before handoff; capture committing before protection and subsequent activation refusal; changes to exact revision, public-ID pairing, consent path and withdrawal list; and rollback when a membership write fails. The ID-pairing test swaps two IDs while keeping the same set of IDs, which a set-only recheck would miss. The tests use controlled callbacks and a local test database, not an independently durable journal or deployed package host. Ruff and mypy exited 0.

{read: ../../app/archive_service/capture.py; ../../docs/specs/archive-format.md#withdrawal-list}
The private `snapshot_at` records the timestamp of the statement pinning the MVCC snapshot. It is not proof that a wall-clock timestamp and the logical snapshot have an exactly identical boundary. The capture rechecks the withdrawal list through its handoff; it does not prove that the package's later build-date list includes a withdrawal occurring after that handoff. The builder and activation path must address that separate integration requirement. The stored exact snapshot timestamp must not be exported in public archive metadata, which permits only its UTC date.

## Recovery and journal dependency

{read: ../../app/privacy_service/operations.py; ../../app/privacy_service/parental.py; ../../app/recovery_service/restore.py; ../../app/recovery_service/restrictions.py; ../../app/core/protection.py; ../../app/archive_service/migrations/0002_publication_protection_view.py}
A verified withdrawal retains `WithdrawalRequest.blocked` as a workflow milestone and sets a distinct lifecycle-owned publication protection for its exact request. Lifecycle, public SQL, parental preview, back-office selection and activation now read the lifecycle protection. A parental authorization withdrawal protects the testimony only when the current baseline is not self-consented; otherwise it blocks parental-path editions only. Restore can encounter an older backup without the request row: it currently installs manual hiding for an exact matching baseline and records that action in a recovery case. Backfilling extant request rows does not reproduce all recovery protections or establish safe exact-identity clearing.

{read: ../../docs/specs/deletion-lifecycle.md#backups; ../../app/recovery_service/journal.py}
The typed recovery log must retain protective records and allocation floors. The current record and replay gaps are assessed in the [typed recovery log review](typed-recovery-log.md). Recovery and affected clearing paths must remain fail-closed when required information cannot be verified.

## M1 contract: exact protection clearing

{read: ../../docs/memory/component-ownership-baseline.md; ../../docs/specs/deletion-lifecycle.md#backups; ../../app/core/protection.py} Lifecycle owns the protection identity `(testimony_id, source_kind, source_id)`. The authority responsible for that cause requests a clear only after determining that the exact cause may be lifted. Clearing one identity does not clear a different cause, contributor hiding, a legal hold, or an edition restriction. For example, clearing withdrawal 10 must not remove withdrawal 11 on the same testimony.

{inferred: ownership baseline and concurrency specification (read)} The coordinating operation owns the outer transaction. It locks and re-reads the testimony and the authoritative cause in the applicable shared lock protocol, then asks lifecycle to clear only the exact current identity. A missing identity returns an explicit absent or stale outcome; it is not proof that the cause was lifted or that the testimony is public. Authorization, source-ID reuse after restore, and the correct action for an absent identity belong to the owning operation and recovery contract, not to an unchecked ID-only delete. Rollback preserves the protection and cannot produce a journal lift.

{read: ../../docs/specs/deletion-lifecycle.md#backups; ../../docs/specs/launch-risk-frontier.md#recovery} The independent lift record must follow the actual outer database commit, not exit from a nested transaction. A failure or uncertain result is not proof that the lift was recorded: do not claim success or reopen affected output while it is unresolved. The existing typed log is the only selected log; manual investigation and temporary unavailability are permitted within the launch frontier. This contract does not prescribe automatic replay or claim that a callback alone meets the durability requirement.

{inferred: current implementation and requirements above (read)} No clear primitive or complete live-publication gate for an unresolved lift exists yet. The M4 implementation must settle durable identity across restore, safe handling of post-commit failure, actual visibility while unresolved, stale-clear and overlapping-protection cases, and the coordinated gate protocol. Until those are implemented and tested, callers must not use a direct delete as a substitute for this contract.

## Remaining coordinated work

{inferred: source paths and binding requirements above (read); gate reproduction and capture tests (verified)}
The local cutover sets distinct lifecycle-owned protection identities while holding the existing testimony lock, backfills blocked requests that still name a testimony, and changes the relevant public and decision-time reads together. It does not expose a protection-clearing operation. Future clearing must name the exact protection and order its durable journal removal after the actual outer commit; stale-clear and restore behavior remain to be established. Exact-baseline recovery and prior contributor hiding remain separate paths. Gate-first locking still needs coordinated replacement, including unrelated-testimony progress. Lifecycle and public SQL now share an eligibility view; the later pure domain predicate and exhaustive agreement remain open.

The backfill and view replacement migrations are intentionally irreversible. A synthetic old-state forward rehearsal is not a rehearsal of the configured database with its disputed migration history. Before an actual rollout, investigate that history and identifier provenance on a protected copy, rehearse the forward path and recovery, and quiesce old writers or prove a compatible cutover. Running an old writer after backfill could otherwise create a withdrawal without the new protection.

{unverified}
No journal-format change, durable-clear operation, provider test, production role check, existing-database repair or restore drill was performed. The local protection cutover and capture prerequisite do not establish a complete M1 or M4 stage, nor do they authorize public collection or edition release.
