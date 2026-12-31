# OutboxMessage

Operational. Mail waiting to be sent after a committed decision or withdrawal step, and the outcome of its send. Sending is at least once ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)).

Personal data: `recipient_email` is personal data. The other fields name a message type and refer to a recipient account; they contain no message text.

Field|Type|Policy|Notes
-|-|-|-
`message`|`line(100)`|`managed(outbox)`|Name of a message in the catalogue ([ADR 0043](../../decisions/0043-reviewable-bilingual-messages.md)). Callers name the message; they do not write its text.
`locale`|`enum(en, fr)`|`managed(outbox)`|Required at enqueue. No default locale is applied.
`facts`|`text(500)`|`managed(outbox)`|Codes and dates that the message's template needs. Never free text.
`account`|`ref(Account, nullify)?`|`managed(outbox)`|Recipient account, read when the message is sent.
`recipient_email`|`email?`|`managed(outbox)`|Set only for a closure notice, which is queued before the account row is deleted. Cleared when the message is sent, withheld or fails permanently.
`state`|`enum(pending, sent, failed, withheld)`|`managed(outbox)`|See the presence matrix and the rules below.
`failure`|`enum(transient, permanent)?`|`managed(outbox)`|`transient`: another attempt is scheduled. `permanent`: no further attempt is made.
`withheld_reason`|`enum(no-contact, recipient-erased)?`|`managed(outbox)`|Why the message was not sent.
`queued_at`|`instant`|`managed(outbox)`|When the message was written. Starts its retention clock.
`next_attempt_at`|`instant?`|`managed(outbox)`|Earliest time of the next attempt.
`claimed_until`|`instant?`|`managed(outbox)`|Lease held by a sender. When the lease expires, the message can be claimed again.
`attempts`|`nat`|`managed(outbox)`|Attempts made so far.
`sent_at`|`instant?`|`managed(outbox)`|When the provider accepted the message.

State and field presence:

Field|Pending|Sent|Failed|Withheld
-|-|-|-|-
`recipient_email`|Optional, for a closure notice only|Absent|Optional, for a closure notice with a transient failure only|Absent
`next_attempt_at`|Required|Absent|Required for transient failure; absent for permanent failure|Absent
`claimed_until`|Optional|Absent|Optional|Absent
`failure`|Absent|Absent|Required|Absent
`withheld_reason`|Absent|Absent|Absent|Required
`sent_at`|Absent|Required|Absent|Absent

Constraints:

1. `sent_at`, when present, is not earlier than `queued_at`.
2. `attempts` is 1 or more when `sent_at` or `failure` is present.

Rules:

1. A message is written in the transaction that commits the decision or withdrawal step that causes it. A message exists exactly when its cause committed.
2. A sender claims a pending message, or a transiently failed message whose next attempt is due, by setting `claimed_until`. It then attempts the send and records the result: `sent`, `failed` with a `failure`, or withheld. Claims follow the [concurrency rules](../concurrency.md#conflicts-and-their-resolution). The sender is a systemd timer that runs every 5 minutes.
3. A transient failure sets `failure` to `transient` and schedules `next_attempt_at` 15 minutes after the first failure, 30 minutes after the second, 60 after the third and 120 after the fourth. A permanent failure, or a fifth failed attempt, sets `failure` to `permanent`, clears `next_attempt_at` and signals the custodian ([health checks](../back-office.md#health-checks); [effects the project cannot undo](../deletion-lifecycle.md#effects-the-project-cannot-undo)).
4. A pending or failed message needs a recipient: an account reference or a `recipient_email`. When the account row is deleted and no `recipient_email` is held, the message is withheld with `recipient-erased`.
5. A recipient without a usable contact channel is withheld with `no-contact`, as the [moderation record](ModerationRecord.md) notice rule requires.
6. A crash after the provider accepts a message and before `sent` is recorded sends a duplicate later ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)).
7. `recipient_email` is kept only while the message can still be attempted: it is cleared when the message is sent, withheld or fails permanently.
8. Sent, withheld and permanently failed rows are deleted one year after `queued_at`, under `routine-case-retention` ([retention schedule](../retention.md), row 36).
9. A closure notice carries its `recipient_email`, because its account row is deleted in the same closure, and the notice is sent only after that commit.
10. Mail that carries a secret link is not queued. Sign-in, parental request and parental receipt mail are sent once, directly after the commit that causes them ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)).
