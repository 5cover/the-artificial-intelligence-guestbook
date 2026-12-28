# OperatorCase

Operational.

One item of private back-office work, shown as a card ([back office](../back-office.md); [ADR 0034](../../decisions/0034-private-back-office-and-action-history.md)). A case groups the actions about one operational issue over time; it is not an immutable global log.

Field|Type|Class|Notes
-|-|-|-
`id`|`id`|operational
`kind`|`enum(moderation, report, appeal, privacy, edition, service)`|operational|`appeal`: a registered review request, which suspends any scheduled effect of the decision on the same target ([ModerationRecord](ModerationRecord.md#deferred-effects))
`target_public_id`|`public_id?`|operational|Safe locator where one exists
`target_testimony`|`ref(Testimony, nullify)?`|operational|For never-published work; cleared if that testimony is deleted, and removed when the case ends
`opened_at`|`instant`|operational|Actual receipt time for a request or report
`deadline_at`|`instant?`|operational|Where a response deadline applies
`state`|`enum(open, waiting, closed)`|operational|A failed action or pending follow-up cannot be closed
`closed_at`|`instant?`|operational
`events`|`list(CaseEvent)`|operational|In time order; empty when every action has its own record

## CaseEvent

A named structured value recording an operation that has no record of its own: a job run, an edition operation, a notification failure, a failed attempt or a retry. Moderation decisions, withdrawal requests and notices are their own records and are linked by the case's target, not copied into events.

Field|Type|Class|Notes
-|-|-|-
`at`|`instant`|operational|UTC
`actor`|`line(100)?`|operational|Stable operator identifier, not an email address; absent for a named automated job. It is not a contributor-account reference that would be broken by account closure.
`job_name`|`line(100)?`|operational|Required when `actor` is absent
`action`|`line(100)`|operational|Named domain or job operation
`target_revision`|`ref(Revision, nullify)?`|operational|Exact candidate while its revision row exists; cleared if that row is erased
`rule_or_request`|`line(200)?`|operational|Rule code or request reference, not the erased value
`outcome`|`enum(succeeded, failed, pending)`|operational|An attempted action is never assumed successful
`follow_up`|`line(500)?`|operational|Minimal next step, not testimony text or email body

The card's history view merges the case's events with its linked records (moderation records, withdrawal requests, notices and edition registry entries), ordered by time, so the same decision is never stored twice. An event is written with its operation where practical. For interrupted external work, record the current step, observed facts, any uncertainty and the investigation or permitted follow-up; do not infer completion from an attempt or repeat an ambiguous effect automatically. Only an established state change authorizes a public-effect confirmation. Keep the case and its events for the case's retention period and delete them together when it ends under the [retention schedule](../retention.md); minimal statutory evidence lives in its existing record. Do not copy secret text, erased values or entire messages into a case.

For a recoverable multi-step operation, the case history or linked operation record must identify the operation and its current step unambiguously, including after a restart. Serialize competing attempts to advance that operation. Where the action and advancement are both database changes, commit them together; where the action is external, record its step before attempting it and advance only after recording the evidence required by that step. A marker alone cannot distinguish an action not started from an external action completed immediately before a crash.
