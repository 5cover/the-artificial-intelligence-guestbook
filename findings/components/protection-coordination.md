# Publication protection and capture coordination

## Scope and current disposition

{read: ../../docs/memory/component-ownership-baseline.md; ../../docs/specs/concurrency.md; ../../docs/specs/deletion-lifecycle.md; ../../docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md}
The owner selected lifecycle ownership of exact publication-protection identities. This investigation traces the existing gate, withdrawal, parental withdrawal, public view, edition capture and recovery boundaries. It does not claim that protection, journal coordination or the application baseline is frozen. The existing configured database was not migrated or reset.

## Reproduced shared-gate serialization

{verified: uv run --locked --env-file .env pytest ignore/protection-boundary/test_gate_progress.py -q --tb=short}
One two-connection test passed. It paused an actual first-testimony approval in its reservation callback after the approval acquired `EditionGate` row 1. A second connection attempted approval of a different testimony with a 500 ms PostgreSQL lock timeout and received the expected lock-timeout error; the first approval then completed. This demonstrates that the existing shared gate prevents unrelated approval progress under those conditions. It does not prove a deadlock or characterize every possible operation. The disposable reproduction is retained under `ignore/protection-boundary/`.

{read: ../../app/core/operations.py; ../../app/core/moderation.py; ../../app/privacy_service/operations.py; ../../app/privacy_service/parental.py; ../../app/archive_service/views.py; ../../app/notifications/parental_expiry.py}
The gate still serializes lifecycle, protective, edition and several read paths. Removing it from only one writer would invalidate assumptions made by the remaining paths. A complete replacement must coordinate the lock order and public reads, not merely change the name or location of the blocking flag.

## Independent capture prerequisite

{read: ../../app/archive_service/capture.py}
The working implementation now separates a read-only repeatable-read capture from a second, durable handoff transaction. The first transaction captures records, membership facts and the withdrawal list from one PostgreSQL MVCC snapshot. The second takes the existing edition gate and rechecks, per testimony, its public ID, exact archived revision and consent path, as well as current public eligibility and the captured withdrawal list. A mismatch refuses the handoff before creating a candidate. Candidate and membership writes commit or roll back together. The existing gate remains a prerequisite: all writers affecting these facts must still respect it until the replacement coordination protocol is implemented.

{verified: uv run --locked --env-file .env pytest app/archive_service/tests/test_capture.py -q --tb=short; uv run --locked ruff check app/archive_service/capture.py app/archive_service/tests/test_capture.py; uv run --locked mypy}
The targeted suite exited 0 with 17 passed. It verifies the PostgreSQL transaction's reported `repeatable read` isolation and read-only setting; protection committing before handoff; capture committing before protection and subsequent activation refusal; changes to exact revision, public-ID pairing, consent path and withdrawal list; and rollback when a membership write fails. The ID-pairing test swaps two IDs while keeping the same set of IDs, which a set-only recheck would miss. The tests use controlled callbacks and a local test database, not an independently durable journal or deployed package host. Ruff and mypy exited 0.

{read: ../../app/archive_service/capture.py; ../../docs/specs/archive-format.md#withdrawal-list}
The private `snapshot_at` records the timestamp of the statement pinning the MVCC snapshot. It is not proof that a wall-clock timestamp and the logical snapshot have an exactly identical boundary. The capture rechecks the withdrawal list through its handoff; it does not prove that the package's later build-date list includes a withdrawal occurring after that handoff. The builder and activation path must address that separate integration requirement. The stored exact snapshot timestamp must not be exported in public archive metadata, which permits only its UTC date.

## Recovery and journal dependency

{read: ../../app/privacy_service/operations.py; ../../app/privacy_service/parental.py; ../../app/recovery_service/restore.py; ../../app/recovery_service/restrictions.py; ../../app/archive_service/migrations/0001_public_views.py}
Currently a verified withdrawal sets `WithdrawalRequest.blocked`; the lifecycle, public SQL view and activation query that flag. A parental authorization withdrawal blocks the testimony only when the current baseline is not self-consented; otherwise it blocks parental-path editions only. Restore can encounter an older backup without the request row: it currently installs manual hiding for an exact matching baseline and records that action in a recovery case. A replacement that backfills only extant request rows would not reproduce all recovery protections or establish safe exact-identity clearing.

{read: ../../docs/specs/deletion-lifecycle.md#backups; ../../app/recovery_service/journal.py; ../../findings/architecture/open-decisions-and-limits.md}
The binding journal requires each version to hold the full current erased-target set, restrictions in force and public-ID high-water mark, plus the preceding version's digest. The current authenticated `RecoveryRecord` holds one operation with `operation_id`, `kind`, `stage`, `order`, target IDs and optional `revision_number`; its loader rejects extra record fields. It is not a full-state linked version. In particular, the existing per-testimony `revision_number` evidence is not part of the specified full-state high-water mark, while the revision specification requires non-reuse after restore. The owner decision on whether and how to carry that revision floor in the authoritative journal state remains open; this investigation does not authorize an enlargement of journal contents.

{inferred: binding journal version and pruning rules (read); current RecoveryRecord and loader (read); revision non-reuse requirement (read)}
Concrete choices for owner review are: retain per-testimony revision floors in the authoritative full-state journal, which preserves the information needed for non-reuse but changes its specified contents; or omit them from that state, which leaves non-reuse after old event evidence is pruned unestablished and requires a separately approved way to preserve the guarantee. Retaining an unbounded legacy event stream as an extra authority has its own custody, completeness and retention consequences and does not by itself satisfy the full-state-head contract. Until the decision and a verified implementation exist, keep recovery and affected clearing paths fail-closed rather than treating an old event inventory as proof of the current journal head.

## Remaining coordinated work

{inferred: source paths and binding requirements above (read); gate reproduction and capture tests (verified)}
An implementation must establish and lift exact lifecycle-owned protection identities under the testimony lock, preserve concurrent independent protections, and order durable removal after the actual outer commit. It must migrate and backfill existing blocked requests without losing account-only or parental-editions-only semantics; update the public view and all decision-time reads together; preserve exact-baseline recovery and prior contributor hiding; and replace gate-first locking across the relevant writers and readers without deadlocks. Tests must cover stale clear, both publication/protection orders, unrelated-testimony progress, SQL/domain predicate agreement, rollback and old-backup replay. Fresh and restored-existing-history database rehearsals remain necessary before any persistence rollout.

{unverified}
No protection-table migration, journal-format change, durable-clear operation, provider test, production role check, existing-database repair or restore drill was performed. The capture prerequisite does not establish a complete M1 or M4 stage, nor does it authorize public collection or edition release.
