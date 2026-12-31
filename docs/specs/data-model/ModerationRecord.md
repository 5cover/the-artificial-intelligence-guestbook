# ModerationRecord

Operational.

## Field policy

`managed(moderation)`: Non-public moderation records used to review and execute decisions. The contributor-facing reason and private note have distinct audiences as stated below. Retention and deletion follow the moderation category, case, hold and review rules in the [retention schedule](../retention.md) and [deletion lifecycle](../deletion-lifecycle.md).

Personal data: A decision, its references or notes can relate to the contributor, moderator or other identifiable people.

Field|Type|Policy|Notes
-|-|-|-
`testimony`|`ref(Testimony)?`|`managed(moderation)`|The link is kept only while an open case or legal hold requires it; the decision record remains
`account`|`ref(Account)?`|`managed(moderation)`|Required for `restrict-account` and `lift-restriction` while the account exists, absent otherwise
`revision`|`ref(Revision, nullify)?`|`managed(moderation)`|The latest revision of the review decided ([Revision](Revision.md), rule 1)
`purged_revisions`|`set(ref(Revision))?`|`managed(moderation)`|Required and nonempty for `purge-revisions` until erase step 4 clears it, absent otherwise. References metadata, never erased values; cleared on withdrawal unless an open case requires them.
`decision`|`enum(approve, return, refuse, unreviewable, return-and-hide, remove, quarantine, lift-hold, restrict-account, lift-restriction, purge-revisions)`|`managed(moderation)`|`unreviewable` closes a candidate the custodian cannot assess safely, without citing a publishing rule ([ADR 0041](../../decisions/0041-review-unfamiliar-languages-locally.md)): a never-published submission is closed with a deferred effect, while an edit is returned without changing access to the prior approved version; `approve` records approval under the [publication rules](Revision.md), or explicitly restores the retained safe approved revision after a mistaken hide; `refuse` closes a never-published submission without a public ID; `remove` withdraws a published testimony; `return` leaves a safe previous version public only if otherwise eligible; `return-and-hide` moves the testimony to `awaiting-edit`; `quarantine` starts a legal hold; `lift-hold` ends it ([Testimony](Testimony.md#active-legal-hold-operational), rule 3); `restrict-account` and `lift-restriction` start and end an account restriction ([ADR 0025](../../decisions/0025-moderator-totp-and-recorded-destructive-actions.md)); a `restrict-account` is recorded with a `refuse` of the account's pending candidate, if any, citing the same rule
`reason`|`text(1000)?`|`managed(moderation)`|Contributor-facing explanation included in the statement of reasons. Cite the applicable publishing rule identifiers. Give actionable guidance on returns; for serious violations, use only the detail needed to explain the decision.
`note`|`text(5000)?`|`managed(moderation)`|Private moderator note. Must not copy the offending content (#41).
`decided_by`|`line(100)`|`managed(moderation)`
`decided_at`|`instant`|`managed(moderation)`
`state`|`enum(applied, scheduled, cancelled)`|`managed(moderation)`|Whether the decision's effect has taken place ([Deferred effects](#deferred-effects))
`effect_due_at`|`instant?`|`managed(moderation)`|When a deferred irreversible effect falls due
`statement_sent_at`|`instant?`|`managed(moderation)`|Statement of reasons to the contributor (DSA art. 17, [legal research on DSA and hosting duties](../../research/legal-landscape.md#dsa-information-society-services-and-lcen-hosting-duties))

Field|Applied|Scheduled|Cancelled
-|-|-|-
`effect_due_at`|Optional, if the effect was deferred|Required|Required

Constraints:

1. `effect_due_at`, when present, is later than `decided_at`.

## Deferred effects

An ordinary `refuse` of a never-published submission erases it promptly, subject to an active hold or preservation duty and the erase-order and recovery-log requirements ([ADR 0038](../../decisions/0038-defer-irreversible-moderation-effects.md)). It is not a scheduled effect. The decision is `applied` when refusal takes effect; this state does not assert that a blocked or interrupted erasure is complete. Keep the case open with its current step and follow-up until erasure is established. A review request can be answered without restoring erased text; the contributor must provide the text again if it is needed. A never-published `unreviewable` closure and a `remove` of published testimony take their protective effect at once and their irreversible effect later. A `remove` of a never-published submission (only under the illegal-content protocol), an `unreviewable` on an edit, a secret purge and a disposal authorized under the illegal-content protocol are applied at once and recorded as `applied` without `effect_due_at`; every other decision is `applied` when recorded.

1. `effect_due_at` is 37 days after `decided_at`: the 30-day review window plus 7 days of grace for a review request sent on the last day.
2. While an `unreviewable` closure is `scheduled`, the submission is out of the review queue and private, and the contributor can cancel it but not edit it. While a `remove` is `scheduled`, the testimony is hidden in `awaiting-edit`, and the contributor can withdraw it but not edit it.
3. The daily job applies each `scheduled` record whose `effect_due_at` has passed through the same domain operation as an immediate decision, then sets it `applied`. It skips a record whose target has an open `appeal` case ([OperatorCase](OperatorCase.md)).
4. Two back-office operations exist on a `scheduled` record: cancel, which sets it `cancelled` and returns the item to review, and apply now, which applies it before its due date. The review request's case records why.

For the action list and operator steps, see [moderate testimonies](../../procedures/moderate-testimonies.md). A purge record uses its private note for the field scope and tracking, not for the purged value.

When a testimony reference is present, the revision and every purged revision belong to it. On withdrawal, the erase order clears a purge record's testimony and revision references unless an open case requires them, so the record keeps its decision without the revision rows. The singular `revision` nullifies if its row is erased. The operational history never preserves erased body text.

Notify each affected user by email for every moderation decision, including approval, return, purge and account actions, where lawful and a usable contact channel exists. Send after the decision commits, with retry on known transient delivery failure; record when sent or why it was withheld or unavailable. An uncertain outcome requires investigation before a resend and can delay the notice ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)). Include the outcome and whether the testimony is now visible when relevant, without disclosing secrets.
