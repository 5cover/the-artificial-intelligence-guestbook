# Recovery journal head adoption boundary

## Scope and finding

{read: ../../docs/specs/deletion-lifecycle.md#backups; ../../docs/specs/concurrency.md; ../../app/recovery_service/journal.py; ../../app/recovery_service/configuration.py}
The specified recovery journal is a sequence of encrypted, full-state versions. A runtime writer holds the journal row lock, reads the next version if a previous writer left it after a failed database commit, and builds on that version. The current implementation instead writes individual encrypted event records using a transaction-scoped advisory lock. Its runtime configuration supplies an age recipient but no age identity. It therefore does not implement full-state head adoption.

{read: ../../docs/decisions/0015-backups-and-transactional-email.md; ../../docs/specs/threat-model.md#backups-and-editions}
The backup encryption private key is held offline. The journal must also be recoverable independently of the original application server. The approved arrangement uses a separate journal decryption key on the server and an independent recovery copy held separately from it; the backup key remains offline ([ADR 0022](../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md)).

{inferred: encrypted full-state head adoption and independent recovery requirements (read); runtime recipient-only configuration (read)}
The writer needs a way to interpret the current full state, including a durable version left by a failed commit, while recovery must remain possible without the server. Server compromise can expose the runtime journal key and accessible journal metadata. The approved custody arrangement does not establish that keys have been provisioned, independent recovery demonstrated, or runtime cutover completed.

## Failure and verification boundaries

{read: ../../docs/specs/deletion-lifecycle.md#open-questions; ../../app/recovery_service/journal.py}
The specification leaves actual provider verification of compliance-mode retention, immediate GET and immediate LIST open. Existing random-key event writes and their checks do not prove that a numbered full-state writer can safely resolve a lost acknowledgment or locate a current head. Provider testing, independent recovery custody and the real restore drill remain outstanding.

{inferred: deletion lifecycle and concurrency specifications (read)}
Before a journal cutover, tests must cover both writer orders under the row lock, a successful object write followed by database rollback and adoption by the next writer, ambiguous provider acknowledgments, missing or corrupt heads, retention failures, pre-commit protective additions, post-commit restriction removals and monotonic public-ID and per-testimony revision floors. Recovery must remain offline if required state cannot be verified or replayed. Local tests alone cannot establish provider behavior or independent recovery.

{unverified}
This investigation did not contact the provider, inspect credentials, provision keys, change the runtime protocol, run a restore drill or establish release readiness.
