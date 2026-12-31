# Recovery risk frontier: accepted first release

{read: ../../docs/constitution/deletion-philosophy.md; ../../docs/constitution/archival-model.md; ../../docs/decisions/0015-backups-and-transactional-email.md; ../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md}
The owner accepted this risk frontier. The binding decision and requirements are recorded in [ADR 0022](../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md), [ADR 0015](../../docs/decisions/0015-backups-and-transactional-email.md), and the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups). The design is one independently recoverable, encrypted log of typed records.

## Purpose

{inferred: deletion philosophy and archival model (read)}
Recover from an ordinary server loss without silently restoring a testimony already withdrawn, re-exposing content known to be restricted, or reusing an already issued testimony identifier. Preserve the archive with a small operation that its custodian can understand, rehearse and carry out. Accept bounded data loss, manual work and downtime rather than automate every disaster scenario.

## Accepted boundary

{inferred: owner direction for one typed log; current journal and identifier requirements (read)}
Keep one logical log outside the server and separate from database backups. Each record has a type and only the identifiers and facts needed for its job, not testimony text, erased values or account email. The minimal record families are: an authorized erasure and its target and scope; a protective restriction or its lifting; a public testimony ID allocation; and a public revision-number allocation for a testimony while the current non-reuse rule remains. Account-only and closed-case erasures require their own typed targets when they occur; a testimony ID cannot identify them. Exact field and edition effects are recorded only where the actual operation needs them, rather than designing a general disaster-recovery workflow in advance.

{inferred: ADR 0022 and deletion lifecycle (read)}
Use the existing backup retention window and independently recoverable keys. A protective or allocation record must be durable before its protected operation is acknowledged or exposed. A failed or uncertain write must not be treated as proof that no record was written. Preserve holds and the scope of the authorized action. Protect the log against disclosure and accidental alteration; the exact storage and write method remains to be selected and tested. A single logical log may have provider-managed backup or object versions; this does not add another authoritative log.

{inferred: backup and recovery requirements (read)}
Restore offline. The custodian obtains the log independently, checks that the available log is the intended current copy as far as the chosen storage and operational evidence can establish, and reconciles typed records with the restored database. Apply withdrawals and other authorized erasures, retain applicable restrictions and holds, and ensure the allocators do not reuse recorded public IDs or revision numbers. Keep affected hosted editions unavailable until their privacy status is reconciled. A missing, unreadable or known-incomplete log, ambiguous target or unresolved hold blocks the affected action and, when safe public operation cannot be established, reopening. These checks are a recovery procedure, not a promise of fully automatic replay.

## Risks accepted

{inferred: ADR 0015 daily backup policy and proposed manual recovery (read)}

- Recent submissions, edits and other data created after the last usable backup may be lost. Daily backups target up to a day of loss only when they succeed; older or unusable backups can mean more loss.
- Recovery can take longer and require the custodian to investigate. In an ambiguous or exceptional case it can remain offline, and an affected edition can remain unavailable.
- A safe edition replacement or a later lawful edit created after the backup may be lost. Where authorized, a privacy revision may omit the affected testimony rather than reconstruct a missing replacement.
- There is no promise to detect every silent provider omission, simultaneous failure or loss of both independent copies. A syntactically valid but stale log may omit an unknown later record. The selected storage and recovery procedure must state the evidence and its limit; a hash chain alone would not prove that no newer suffix is missing.
- Identification evidence created after the last backup may be lost. The log does not contain account emails or reconstruct missing identification records. Whether this recovery-point risk is acceptable under applicable retention obligations requires the pre-launch legal review; no conclusion is asserted here.
- An authorized but rare correction that cannot be safely reconstructed is handled manually, with the affected output unavailable. The project does not promise a general sub-field replay engine.

## Risks not accepted

{read: ../../docs/constitution/deletion-philosophy.md; ../../docs/constitution/archival-model.md}
The system must not intentionally republish a known withdrawn or restricted testimony, disregard an active hold, reuse a recorded public testimony ID, or claim a restore succeeded when required recovery information is known to be missing. It must not include erased content in the log. It must support withdrawal and deletion across project-controlled copies, retain the defined backup expiry window and test deletion and recovery before launch and periodically afterward. Legal duties and the constitution are not waived by this risk frontier.

## Proportionality test

{inferred: owner direction and continuity principle (read)}
Add a recovery mechanism only when it addresses a concrete failure inside this frontier, is needed by a binding requirement or applicable law, and is proportionate to its implementation, testing and ongoing custodial cost. Document what it protects and what remains lost if it fails. Do not treat every imaginable failure as requiring automation; prefer an explicit manual procedure and temporary unavailability when those meet the objective. This criterion does not by itself authorize noncompliance with a binding rule.

## What this changes and does not change

{read: ../../docs/specs/deletion-lifecycle.md#backups; ../../docs/specs/concurrency.md; ../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md}
The full-state-per-change format, predecessor digest chain, mandatory orphan-head adoption and associated protocol are no longer required; the binding documents record the selected boundary. The owner's previously approved revision-floor and runtime-key decisions remain binding until explicitly revised. The record types above preserve the revision-floor objective without requiring a full-state head, but do not by themselves prove a storage protocol or implement it.

{unverified}
No provider, restore drill, key custody, complete-log detection or legal compliance has been verified by this document. No production recovery behavior is changed by it.
