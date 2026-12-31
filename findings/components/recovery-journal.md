# Recovery journal storage component review

## Scope and disposition

{read: app/recovery_service/journal.py; app/recovery_service/configuration.py; docs/specs/deletion-lifecycle.md; docs/specs/concurrency.md; docs/specs/invariants.md; docs/decisions/0015-backups-and-transactional-email.md; docs/decisions/0022-restore-journal-and-closed-case-deletion.md} This independent, nonbinding assessment covers journal storage and configuration, their callers at the interface boundary, the backup contract and invariant I13. It does not authorize implementation changes or amendments to binding documents.

{inferred: contract and implementation read; targeted tests verified below} **Provisional freeze readiness: not ready.** The current record store is a useful prototype but does not implement the binding full-state chained journal. A successful record read or local mock test cannot establish a current, complete journal or authorize reopening. The required provider and independent-recovery checks remain open.

## Findings

### RJ-1: Storage protocol differs from the binding journal protocol

{read: docs/specs/deletion-lifecycle.md, Backups; docs/specs/concurrency.md, Journal writes; app/recovery_service/journal.py; app/recovery_service/reservations.py; app/recovery_service/restrictions.py} The specification requires each numbered, write-once version to contain the full resulting state and predecessor digest, with writers holding a database row lock, adopting a previously written next version, and restore verifying the chain. The implementation writes individually encrypted prepared and committed operation records under random keys; neither full state, predecessor digest, numbered head nor head adoption exists. Callers use a transaction-scoped PostgreSQL advisory lock and a sequence rather than the specified row lock. Post-commit confirmations run separately. No digest chain can be verified by the reader.

{inferred: binding contract and implementation read} This is a material contract mismatch, not just a storage naming difference. Resolving it requires an explicitly authorized change to the implementation or, subject to project authority, the binding documents. The assessment does not select either outcome. In particular, pruning individual records as if each object were a full-state head can lose evidence still required by a restorable backup.

### RJ-2: Completeness and currentness are not independently established

{read: app/recovery_service/journal.py, load_current_records; app/recovery_service/README.md} The listing reader trusts the provider to enumerate every version and checks for a supplied operation UUID anchor. It computes a receipt digest from a first fetch and verifies a second fetch against that digest; this is not an independently witnessed inventory. An anchor detects its own absence, not omission of unknown records, including newer ones. Anchor custody, rotation and bootstrap are not implemented. The provider listing, locking and access assumptions need the real-infrastructure drill; configuration validation does not check them.

{inferred: reader behavior and ADR 0022 read} A returned list is not by itself proof of a current, complete journal. Treating it as such could reopen with missing restrictions or erased targets. The module does not enforce the offline gate; that is an external restore responsibility.

### RJ-3: Retention and lifecycle of evidence are not implemented end to end

{read: app/recovery_service/journal.py; docs/specs/deletion-lifecycle.md, Backups; app/recovery_service/README.md} Each append requests compliance retention until 31 days after caller-supplied time and verifies the returned version's retention. Listing requires at least 30 days from the provider's modification timestamp, but does not itself check that the lock is still active at restore time. There is no snapshot-aware pruning, checkpoint, or carry-forward of the full current state here. The specification permits pruning only when no remaining restorable backup can reintroduce the data and the full-state head verifies.

{inferred: storage and contract read} Retention of each standalone record alone does not demonstrate preservation of all evidence needed across subsequent backups or safe deletion of old evidence. Clock accuracy and provider enforcement are deployment prerequisites; a real provider check and recovery drill are needed.

### RJ-4: Record model and replay are incomplete for the required lifecycle

{read: docs/specs/deletion-lifecycle.md, Backups; app/recovery_service/journal.py; app/recovery_service/README.md} The record has three kinds and scopes but no representation of a restriction removal or full current restrictions state. The package README identifies missing narrower correction and secret-purge replay, hosted artifact verification, recovery case resolution and a complete reopening gate. Closed illegal-content files and the remaining required erase-order coverage are not established by this storage review. Prepared-only non-reservations cause reconciliation to fail, while prepared reservations are retained; a commit without preparation, differing stages, duplicate ordering positions or inconsistent duplicates also fail.

{inferred: read contract, implementation and package limitations} I13 cannot be claimed from this component alone: idempotent application, closed-account protection, retention clocks and service-offline enforcement depend on restore integration outside the storage primitive. This assessment did not audit that integration.

## Interfaces, ownership and failure semantics

{read: app/recovery_service/journal.py; app/recovery_service/configuration.py} `RecoveryRecord(operation_id, kind, stage, order, testimony_id, revision_id=None, account_id=None, public_id=None, revision_number=None, scope="testimony", request_id=None, edition_ids=(), effective_at=None)` is frozen metadata. The caller allocates and reuses an operation UUID and allocates ordering under its operation lock. It validates kinds, scopes, positive integer identifiers, selected target constraints, edition ID shape and timezone-aware timestamps; it does not establish authorization, target existence or complete semantic coverage. `ObjectReceipt(key, version_id, sha256)` identifies a version and ciphertext digest; its independence depends on where a caller stores it.

{read: app/recovery_service/journal.py} `append_record(client, bucket, recipient, record, now, authentication_key) -> ObjectReceipt` canonicalizes JSON, authenticates it with a shared key, encrypts it with an age recipient, writes a new random S3 object with a SHA-256 checksum request and compliance retention, and checks version ID and retention before returning. Errors propagate. A timeout or failed confirmation may follow a successful write: retry must preserve operation identity and reconcile copies. The function itself does not retain the receipt independently or make the database transaction atomic with the provider.

{read: app/recovery_service/journal.py} `load_record(client, bucket, receipt, identity, authentication_key) -> RecoveryRecord` fetches the exact version, closes its body, checks the 64 KiB ciphertext limit and trusted-receipt digest, decrypts and authenticates the envelope and validates its shape. `reconcile_records(records) -> list[RecoveryRecord]` deduplicates matching retries, rejects ambiguities and sorts by order; it neither proves inventory completeness nor mutates the database. `load_current_records(client, bucket, identity, authentication_key, required_anchor) -> list[RecoveryRecord]` paginates all versions, validates retention and records, and requires the anchor; it does not reconcile or replay. Exceptions propagate and must not be interpreted as successful recovery.

{read: app/recovery_service/configuration.py; app/guestbook/settings.py; pyproject.toml} `JournalConfiguration` holds endpoint, region, bucket, recipient, access credentials and authentication key, hiding secrets from its representation. `publication_reservations()` validates basic configuration and constructs a boto3 S3 client with three-second connect and five-second read timeouts and one total attempt. `restrictions()` reuses that configuration. `journal_configuration_from_settings()` requires the seven `RECOVERY_JOURNAL_*` settings, validates hex key and age recipient, and constructs the client; environment names use the `GUESTBOOK_` prefix. It does not make a provider request or verify recovery readiness. Declared direct external dependencies include boto3 and pyrage. The private age identity and independent copies of recovery credentials and authentication key are operational custody responsibilities, not supplied by these interfaces.

## Verification and limits

{verified: uv run --locked pytest app/recovery_service/tests/test_journal.py app/recovery_service/tests/test_configuration.py -q, exit 0} The bounded existing suite reported **10 passed**. It exercises mocked object writes, encryption and retention acknowledgment, record loading and reconciliation, listing with an anchor, and configuration validation. These tests do not establish actual provider consistency, durable independent custody, current inventory, full-state chain compliance, full lifecycle replay or offline gating. No database integration suite, real-provider operation, restore drill, security audit or production deployment was performed.

{verified: gh project view 23 --owner 5cover --format json, exit 0} The public project was accessible; this metadata query did not examine individual project items or verify their status.
