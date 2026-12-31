# Independent review: typed recovery log

{read: ../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md; ../../docs/specs/deletion-lifecycle.md; ../../docs/specs/concurrency.md; ../back-on-track/RECOVERY_RISK_FRONTIER.md; ../../app/recovery_service/README.md; ../../app/recovery_service/journal.py; ../../app/recovery_service/restrictions.py; ../../app/recovery_service/reservations.py; ../../app/recovery_service/erasures.py; ../../app/recovery_service/restore.py; ../../app/recovery_service/configuration.py; ../../app/recovery_service/state.py}
This is a nonbinding code-reading assessment against the accepted one-log contract. It does not establish that provider storage works, that recovery is operational, or that tests pass. The implementation is a partial prototype, not evidence of launch readiness. The public Project was accessible via `gh project view 23 --owner 5cover --format json`; its item statuses were not examined.

## Retain and verify

{inferred: journal.py, reservations.py, erasures.py and restore.py (read); deletion lifecycle backup requirements (read)}

- Retain the idea of fixed, content-free typed records, explicit target identity, encrypting before upload, and refusing to equate a failed or timed-out write with an absent record. Retry deduplication and conflicting-evidence rejection are useful bounded behavior. The exact record schema and storage protocol still need to cover the accepted contract.
- The allocation adapters record reservations before returning values; the restore floor code takes maxima instead of lowering a restored floor. Full-testimony and account adapters record before the database operation and confirm after its commit. The latter confirmation is evidence of a committed action, not authorization to disregard a hold. Existing exact-target and hold checks, and conservative handling of prepared-only restrictions, are useful candidates to retain when simplifying the protocol.
- Existing tests under `app/recovery_service/tests/` are candidates for regression coverage of the retained behavior, not proof of actual storage, full integration, or safe reopening. The disconnected full-state codec in `state.py` is not the typed event log; its predecessor chain and full-state-per-change design are no longer requirements. Reuse its small value validation only if needed, rather than adopting the unused protocol.

## Concrete gaps and bounded next work

{inferred: journal.py and restrictions.py (read); deletion lifecycle backup timing and retention (read)}

- **Restriction lift:** `RecoveryRecord` has no lifting type, no identity linking a lift to an individual restriction, and no restriction kind distinguishing hide, hold, withdrawal or correction. `RecoveryRestrictions.prepare` only adds restrictions and schedules confirmation after commit. Containment cannot distinguish a later valid lift from an active restriction. Add the minimum typed identity and lifting record needed for actual operations; append the lift only after the outer database commit. A failed or uncertain append must leave affected output unresolved. Reconcile separate overlapping restrictions independently and test a lift racing another restriction, a rolled-back lift, and uncertain post-commit write. This protects active restrictions without treating a lift as authority to erase or release unrelated protection.

{inferred: journal.py, erasures.py and privacy.py (read); deletion lifecycle backup coverage (read)}

- **Coverage and integration:** the current scopes are testimony, account and parental-editions-only. They cannot express closed-case targets or exact narrower correction and secret-purge scopes; the erasure adapters cover published withdrawal and account closure only. Never-published cancellation, refusal and expiry, hides, holds, corrections, and closure of illegal-content files need appropriate typed facts at their real operations. Add coverage alongside each implemented lifecycle action, including account-only and closed-case identities, without a speculative generic sub-field replay engine. Inspect actual callers and ensure no action is acknowledged or exposed before its required durable record. Rare ambiguous corrections can remain unavailable for manual resolution.

{inferred: configuration.py and journal.py (read); ADR 0022 key custody (read)}

- **Key custody:** runtime configuration supplies an age public recipient and separate authentication key, while decryption requires an age private identity only passed to readers. This does not implement the accepted requirement that a journal decryption key be available on the application server and that an independent recovery copy be held separately from it, distinct from the offline backup decryption key. Align configuration and operational custody with that decision; demonstrate independent recovery and key separation, without putting secrets in the repository. The README's public-key-only runtime statement conflicts with ADR 0022.

{inferred: journal.py, restore.py and README.md (read); deletion lifecycle backup retention (read)}

- **Pruning and recovery:** individual objects receive a 31-day lock, but no pruning, retained-current-protection reconciliation, or durable consolidation of public and revision floors is implemented. Lock expiry is not a pruning procedure, and automatically deleting all old objects would lose floors and potentially still-needed restrictions. Define and test retention against the oldest restorable backup, including active restrictions and relevant lifts; retain allocation floors indefinitely without reducing them. Reconciliation must investigate ambiguous records and holds, avoid undoing later lawful edits, keep affected hosted artifacts unavailable and document the outcome. Existing replay functions and unresolved-case check are partial, not a complete offline restore or reopening procedure.

{inferred: journal.py and README.md (read); deletion lifecycle storage selection (read)}

- **Actual storage:** the code implements random encrypted objects, version listing, compliance retention checks and an independently known anchor, but actual provider behavior, access after server loss, and currency evidence are unverified. The binding specification leaves the storage and write method open. Select and test a proportional method on actual infrastructure, including concurrent writes and ambiguous outcomes, with independent access and bounded currency evidence. An anchor detects absence of a known object, not every missing later object; its mandatory custody and rotation are implementation choices, not accepted requirements. Provider versions are not another authoritative log. Avoid retaining the anchor or object-lock protocol merely because the prototype uses it; retain only what the selected tested method needs.

{inferred: reservations.py, restrictions.py, erasures.py and restore.py (read); concurrency principles and recovery log writes (read)}

- **Advisory lock:** the writers and floor restore call `pg_advisory_xact_lock`, contrary to the concurrency specification's explicit prohibition. Remove that scheme as part of selecting the write method, preserving each required record under concurrent writers and uncertain outcomes. PostgreSQL sequences and row locks may serve their documented local purposes; independent journal durability and restore must not depend on the database surviving. Test independent concurrent writers and their failure outcomes rather than assuming a replacement lock is needed.

## Boundary and verification

{read: ../back-on-track/RECOVERY_RISK_FRONTIER.md; ../../docs/specs/deletion-lifecycle.md}
The accepted boundary allows downtime, manual investigation, loss of recent edits and inability to detect every silently omitted later record. It does not allow known missing recovery information to be represented as success, re-exposure of known restricted data, ignored holds, reused recorded identifiers, or erased content in the log. Pre-launch legal review of possible loss of post-backup identification evidence remains open. Actual provider selection, operational custody, storage tests, hosted artifact reconciliation and a real total-server-loss drill remain unverified.

{unverified}
No application code was changed and no automated tests or provider operations were run for this review.
