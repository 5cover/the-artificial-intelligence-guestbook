# 0039. Stage back-office decisions and apply them as separate operations

Status: Accepted (2026-12-13)

## Context

[ADR 0034](0034-private-back-office-and-action-history.md) introduced the private workbench and required that an attempted action be distinguishable from a completed one, but left its layout and the moment decisions take effect open. Applying a decision on each click gives no chance to review a session's choices before they take effect. A failure partway through a multi-step operation could leave a state that only handwritten SQL would repair, which the project forbids. With several kinds of work, deadlines and deferred effects, the custodian needs the state of every item to be explicit and the most important work to be the most visible.

## Decision

1. The back office is a set of tabs (To do, Awaiting contributor, Scheduled, History, and further waiting tabs where a flow needs one). Each tab is a split view: a single-column list of cards on the left and the selected card's details on the right. A card is one operational case; actions move it between tabs. Tables are not used for the work lists.
2. "To do" is ordered by a fixed domain priority (failed operations, then urgent reports and holds, privacy exposure, high-priority reports, review requests, other privacy requests, normal reports, submission and edit reviews, low-priority reports), then by deadline, then by waiting time. Cards show waiting time, deadlines and a late warning where a deadline applies.
3. Decisions are staged in a session tray and applied together when the custodian confirms, or one at a time for urgent actions.
4. Apply each staged decision as its own domain operation, not as part of one transaction for the whole tray. Commit database changes that must occur together in one transaction. Order safely reversible work before irreversible effects where safety and dependencies permit; required protective blocks and journal entries precede erasure. Send completion emails after the relevant result commits, from durable unsent records. A database rollback does not undo an external effect.
5. Show each result as completed, pending or failed, with the current meaningful step and known follow-up. Persist the current step before executing it for operations that need recovery across interruptions; entering a step does not establish that it succeeded. Unexpected ambiguous external outcomes require custodian investigation, not automatic repetition. Known safe retries remain permitted. Keep protective restrictions until their removal is authorized and safe.

## Consequences

- The [back-office specification](../specs/back-office.md) defines the tabs, the priority order and the application rules.
- A failed database transaction rolls back its own changes, but a multi-system operation can leave protective or uncertain external effects. Recovery uses the case and documented operations, not handwritten SQL; no blanket claim that retry is safe is made.
- A decision staged but not applied is lost if the session expires, which is harmless because nothing took effect.
- Revisit the single-session tray if a second moderator joins, since staged actions are not shared.
