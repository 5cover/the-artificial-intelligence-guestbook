# 0024. Record the end of a legal hold, and keep 15-minute parental links

Status: Accepted (2026-11-30)

Issue: #24, #41

## Context

A legal hold opens with a `quarantine` moderation record, which the testimony's `active_legal_hold` references ([Testimony](../specs/data-model/Testimony.md#active-legal-hold-operational)). Ending the hold cleared that reference and left no record of who ended it, when, or on what authority. The alternative, having the custodian clear holds by hand in the admin or the database, would put an untraced write on the most sensitive content the project holds, outside the moderation records.

Parental confirmation links use the 15-minute magic-link lifetime of the [threat model](../specs/threat-model.md#authentication-and-accounts). A longer lifetime for parents would have amended that requirement for a single flow.

## Decision

1. Add `lift-hold` to the moderation decisions. Ending a hold, whether opened by a moderator or by automatic hiding, writes a `lift-hold` moderation record and clears `active_legal_hold` in the same transaction. The record cites the authorizing rule or protocol step in `reason`, may carry a private `note`, and records `decided_by` and `decided_at`. It does not change the lifecycle state or the revisions.
2. Any correction, return or removal that the hold requires is its own moderation decision, recorded before the `lift-hold` or in the same transaction. The `quarantine` record and the `lift-hold` record together give the history of each hold.
3. Holds are never cleared by hand outside this decision.
4. Parental confirmation links keep the 15-minute lifetime. A parent whose link has expired asks for a new one, within the limit of 3 requests per parent address per day. The threat model is unchanged.

## Consequences

Every hold has a traceable end in the moderation records, which also serve the open question of an audit log for destructive actions. The prototype ends holds by approval or by dismissing reports, with no record of the release; it must be changed to write `lift-hold` ([ADR 0018](0018-implementation-choices-of-the-mvp.md), "Revisions and review"). Parents who do not act within 15 minutes need a second request; if that proves to be a frequent cause of failed consent, revisit item 4.
