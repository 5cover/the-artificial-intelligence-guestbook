# 0039. Stage back-office decisions and apply them as separate operations

Status: Accepted (2026-12-13)

## Context

[ADR 0034](0034-private-back-office-and-action-history.md) introduced the private workbench and required that an attempted action be distinguishable from a completed one, but left its layout and the moment decisions take effect open. Applying a decision on each click gives no chance to review a session's choices before they take effect. A failure partway through a multi-step operation could leave a state that only handwritten SQL would repair, which the project forbids. With several kinds of work, deadlines and deferred effects, the custodian needs the state of every item to be explicit and the most important work to be the most visible.

## Decision

1. The back office is a set of tabs (To do, Awaiting contributor, Scheduled, History, and further waiting tabs where a flow needs one). Each tab is a split view: a single-column list of cards on the left and the selected card's details on the right. A card is one operational case; actions move it between tabs. Tables are not used for the work lists.
2. "To do" is ordered by a fixed domain priority (failed operations, then urgent reports and holds, privacy exposure, high-priority reports, review requests, other privacy requests, normal reports, submission and edit reviews, low-priority reports), then by deadline, then by waiting time. Cards show waiting time, deadlines and a late warning where a deadline applies.
3. Decisions are staged in a session tray and applied together when the custodian confirms, or one at a time for urgent actions.
4. Each staged decision is applied as its own atomic domain operation, not as part of one transaction for the whole tray. Effects outside the database are ordered so that a failed operation has changed nothing: required journal entries are written before the erasure commits, and emails are sent after commit from unsent records, with retries.
5. Each result is shown as succeeded or failed, and a failure names its next step from a closed list.

## Consequences

- The [back-office specification](../specs/back-office.md) defines the tabs, the priority order and the application rules.
- A failed action is always safe to retry, and no failure requires a database repair.
- A decision staged but not applied is lost if the session expires, which is harmless because nothing took effect.
- Revisit the single-session tray if a second moderator joins, since staged actions are not shared.
