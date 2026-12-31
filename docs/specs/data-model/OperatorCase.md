# OperatorCase

Operational.

One item of private back-office work, accessible from the task lists ([back office](../back-office.md); [ADR 0034](../../decisions/0034-private-back-office-and-action-history.md)). A case groups the actions about one operational issue over time; it is not an immutable global log.

## Field policy

`managed(case)`: Non-public back-office case and event data used to coordinate work and record outcomes. Access follows the [back-office specification](../back-office.md); event content and retention follow the rules below.

Personal data: Case targets, actor identifiers and event descriptions can relate to identifiable people, depending on the case and linkage.

Field|Type|Policy|Notes
-|-|-|-
`id`|`id`|`managed(case)`
`kind`|`enum(moderation, report, appeal, privacy, edition, service)`|`managed(case)`|`appeal`: a registered review request, which suspends any scheduled effect of the decision on the same target ([ModerationRecord](ModerationRecord.md#deferred-effects))
`target_public_id`|`public_id?`|`managed(case)`|Safe locator where one exists
`target_testimony`|`ref(Testimony, nullify)?`|`managed(case)`|For never-published work; removed when the case ends
`opened_at`|`instant`|`managed(case)`|Actual receipt time for a request or report
`deadline_at`|`instant?`|`managed(case)`|Where a response deadline applies
`state`|`enum(open, waiting, closed)`|`managed(case)`|A failed action or pending follow-up cannot be closed
`closed_at`|`instant?`|`managed(case)`
`events`|`list(CaseEvent)`|`managed(case)`|In time order; empty when every action has its own record

## CaseEvent

A named structured value recording an operation that has no record of its own: a job run, an edition operation, a notification failure, a failed attempt or a retry. Moderation decisions, withdrawal requests and notices are their own records and are linked by the case's target, not copied into events.

Field|Type|Policy|Notes
-|-|-|-
`at`|`instant`|`managed(case)`|UTC
`actor`|`line(100)?`|`managed(case)`|Stable operator or system identifier, not an email address; absent for a named automated job. It is not a contributor-account reference that would be broken by account closure.
`job_name`|`line(100)?`|`managed(case)`|Required when `actor` is absent
`action`|`line(100)`|`managed(case)`|Named domain or job operation
`target_revision`|`ref(Revision, nullify)?`|`managed(case)`|Exact candidate while its revision row exists
`rule_or_request`|`line(200)?`|`managed(case)`|Rule code or request reference, not the erased value
`outcome`|`enum(succeeded, failed, pending)`|`managed(case)`|An attempted action is never assumed successful
`follow_up`|`line(500)?`|`managed(case)`|Minimal next step, not testimony text or email body

The case history view merges the case's events with its linked records (moderation records, withdrawal requests, notices and edition registry entries), ordered by time, so the same decision is never stored twice. An event is written with its operation where practical. For interrupted external work, record the current step, observed facts, any uncertainty and the investigation or permitted follow-up; do not infer completion from an attempt or repeat an ambiguous effect automatically. Only an established state change authorizes a public-effect confirmation. Keep the case and its events for the case's retention period and delete them together when it ends under the [retention schedule](../retention.md); minimal statutory evidence lives in its existing record. Do not copy secret text, erased values or entire messages into a case.

When a refused never-published submission is erased, its nullable testimony and revision references no longer identify it. The custodian uses the contributor's reply to the decision email and retained decision details to identify the review manually; the deleted text is not restored or retained in the case. If identification remains uncertain, ask the contributor for the relevant decision details before acting. Record the review and outcome without creating a public testimony ID for the refused submission.

For a recoverable multi-step operation, the case history or linked operation record must identify the operation and its current step unambiguously, including after a restart. Serialize competing attempts to advance that operation. Where the action and advancement are both database changes, commit them together; where the action is external, record its step before attempting it and advance only after recording the evidence required by that step. A marker alone cannot distinguish an action not started from an external action completed immediately before a crash.
