# OutboxMessage

Operational. Mail waiting to be sent after a committed decision, withdrawal step or report, and the outcome of its send ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)).

Personal data: `recipient_email` is personal data. References to accounts and notices can also identify people. The outbox contains no message text or copied report contact.

Field|Type|Policy|Notes
-|-|-|-
`message`|`line(100)`|`managed(outbox)`|Name of a message in the catalogue ([ADR 0043](../../decisions/0043-reviewable-bilingual-messages.md)). Callers name the message; they do not write its text.
`locale`|`enum(en, fr)`|`managed(outbox)`|Required at enqueue. No default locale is applied.
`facts`|`text(500)`|`managed(outbox)`|Codes and dates that the message's template needs. Never free text.
`recipient_kind`|`enum(account, closure, reporter, custodian)`|`managed(outbox)`|Identifies the authorized recipient source, including after a reference is cleared.
`account`|`ref(Account, nullify)?`|`managed(outbox)`|Recipient account, read when the message is sent.
`notice`|`ref(Notice, nullify)?`|`managed(outbox)`|Report whose contact or urgent alert the message concerns.
`recipient_email`|`email?`|`managed(outbox)`|Set only for a closure notice, which is queued before the account row is deleted. Cleared when the message is sent, withheld or fails permanently.
`state`|`enum(pending, processing, uncertain, sent, failed, withheld)`|`managed(outbox)`|See the presence matrix and the rules below.
`failure`|`enum(transient, permanent)?`|`managed(outbox)`|`transient`: another attempt needs custodian action. `permanent`: no further attempt is made.
`withheld_reason`|`enum(no-contact, recipient-erased)?`|`managed(outbox)`|Why the message was not sent.
`queued_at`|`instant`|`managed(outbox)`|When the message was written. Starts its retention clock.
`attempts`|`nat`|`managed(outbox)`|Attempts made so far.
`sent_at`|`instant?`|`managed(outbox)`|When the provider accepted the message.

State and field presence:

Field|Pending|Processing or uncertain|Sent|Failed|Withheld
-|-|-|-|-|-
`recipient_email`|Optional, for a closure notice only|Optional, for a closure notice only|Absent|Optional, for a closure notice with a transient failure only|Absent
`failure`|Absent|Absent|Absent|Required|Absent
`withheld_reason`|Absent|Absent|Absent|Absent|Required
`sent_at`|Absent|Absent|Required|Absent|Absent

Constraints:

1. `sent_at`, when present, is not earlier than `queued_at`.
2. `attempts` is 1 or more when `sent_at` or `failure` is present.

Rules:

1. A message is written in the transaction that commits the decision, withdrawal step or report that causes it. A message exists exactly when its cause committed. A report without a usable email contact needs no acknowledgement message; an anonymous urgent report still produces an urgent custodian alert.
2. Immediately after the transaction commits, the application attempts the pending message and records `processing` before attempting the send. It records the result as `sent`, `failed` with a `failure`, `withheld`, or `uncertain`. Processing left interrupted is unresolved, not automatically retried. The attempt follows the [concurrency rules](../concurrency.md#conflicts-and-their-resolution); there is no separate scheduled sender.
3. A transient failure sets `failure` to `transient` and signals the custodian for manual retry. A permanent failure, or a fifth failed attempt, sets `failure` to `permanent` and signals the custodian ([health checks](../back-office.md#health-checks); [effects the project cannot undo](../deletion-lifecycle.md#effects-the-project-cannot-undo)).
4. The recipient kind determines the source: `account` reads the account email; `closure` uses `recipient_email`; `reporter` reads the usable email contact from the referenced notice; `custodian` reads the configured urgent-alert address. A reporter contact is not copied into the outbox. Never substitute one recipient kind for another. When a needed account or notice has been erased, a message to that person is withheld with `recipient-erased`; do not recreate the contact.
5. A recipient without a usable contact channel is withheld with `no-contact`, as the [moderation record](ModerationRecord.md) notice rule requires. A missing notice needed to render an urgent alert, or a missing or unusable configured custodian address, is an operational failure surfaced to the custodian through the independent monitoring channel, not an anonymous reporter or a successful alert.
6. A crash or uncertain provider response can leave the outcome unknown. The custodian investigates an interrupted `processing` or `uncertain` message before deciding whether to resend it. A resend can produce a duplicate ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)).
7. `recipient_email` is kept only while the message can still be attempted: it is cleared when the message is sent, withheld or fails permanently.
8. Sent, withheld and permanently failed rows are deleted one year after `queued_at`, under `routine-case-retention` ([retention schedule](../retention.md), row 36).
9. A closure notice carries its `recipient_email`, because its account row is deleted in the same closure, and the notice is sent only after that commit.
10. Mail that carries a secret link is not queued. Sign-in, parental request and parental receipt mail are sent once, directly after the commit that causes them ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)).
11. A report acknowledgement and an urgent alert are attempted after the report commits. The urgent alert is attempted first when both are created. Report grounds and another person's identity are not copied into outbox facts or operational logs. Independent monitoring of failure is distinct from the urgent alert itself.

## Notification risk frontier

The [launch risk frontier](../launch-risk-frontier.md#notifications) states the accepted notification limits and the requirements they do not waive.
