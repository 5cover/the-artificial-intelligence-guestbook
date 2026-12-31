# 0039. Confirm back-office actions individually

## Context

[ADR 0034](0034-private-back-office-and-action-history.md) requires that an attempted action be distinguishable from a completed one. One custodian needs to find urgent work and understand the outcomes of operations, including interrupted work across external systems.

## Decision

1. The back office provides small task lists linking to case details and named actions. It makes urgent work, deadlines, failures and pending follow-up conspicuous. The [back-office specification](../specs/back-office.md) defines the work that must be accessible, not a required card or split-view layout.
2. The custodian confirms one action at a time after seeing its target, relevant revision, reason and public effect. There is no session-wide staging tray. Each action is applied independently, including urgent actions.
3. Recheck authorization and the current candidate at application. Commit database changes that must occur together in one transaction. Order safely reversible work before irreversible effects where safety and dependencies permit; required protective blocks and journal entries precede erasure. Attempt completion emails after the relevant result commits, from durable unsent records. A database rollback does not undo an external effect.
4. Show each result as completed, pending or failed, with its current meaningful step and known follow-up. Persist the current step before executing it for operations that need recovery across interruptions; entering a step does not establish that it succeeded. Unexpected ambiguous external outcomes require custodian investigation, not automatic repetition. Known safe retries remain permitted. Keep protective restrictions until their removal is authorized and safe.

## Consequences

- Individual confirmation does not offer a review or reordering of the whole session, and may slow large batches. Revisit batch staging if observed moderation volume warrants it.
- A failed database transaction rolls back its own changes, but a multi-system operation can leave protective or uncertain external effects. Recovery uses the case and documented operations, not handwritten SQL; no blanket claim that retry is safe is made.
