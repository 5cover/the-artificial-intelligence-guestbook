# OutboxMessage

Operational. Mail waiting to be sent after a committed decision or withdrawal step, and the outcome of its send ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)).

Personal data: `recipient_email` is personal data. The other fields name a message type and refer to a recipient account; they contain no message text.

Field|Type|Policy|Notes
-|-|-|-
`message`|`line(100)`|`managed(outbox)`|Name of a message in the catalogue ([ADR 0043](../../decisions/0043-reviewable-bilingual-messages.md)). Callers name the message; they do not write its text.
`locale`|`enum(en, fr)`|`managed(outbox)`|Required at enqueue. No default locale is applied.
`facts`|`text(500)`|`managed(outbox)`|Codes and dates that the message's template needs. Never free text.
`account`|`ref(Account, nullify)?`|`managed(outbox)`|Recipient account, read when the message is sent.
`recipient_email`|`email?`|`managed(outbox)`|Set only for a closure notice, which is queued before the account row is deleted. Cleared when the message is sent, withheld or fails permanently.
`state`|`enum(pending, processing, uncertain, sent, failed, withheld)`|`managed(outbox)`|See the presence matrix and the rules below.
`failure`|`enum(transient, permanent)?`|`managed(outbox)`|`transient`: another attempt is scheduled. `permanent`: no further attempt is made.
`withheld_reason`|`enum(no-contact, recipient-erased)?`|`managed(outbox)`|Why the message was not sent.
`queued_at`|`instant`|`managed(outbox)`|When the message was written. Starts its retention clock.
`next_attempt_at`|`instant?`|`managed(outbox)`|Earliest time of the next attempt.
`attempts`|`nat`|`managed(outbox)`|Attempts made so far.
`sent_at`|`instant?`|`managed(outbox)`|When the provider accepted the message.

State and field presence:

Field|Pending|Processing or uncertain|Sent|Failed|Withheld
-|-|-|-|-|-
`recipient_email`|Optional, for a closure notice only|Optional, for a closure notice only|Absent|Optional, for a closure notice with a transient failure only|Absent
`next_attempt_at`|Required|Absent|Absent|Required for transient failure; absent for permanent failure|Absent
`failure`|Absent|Absent|Absent|Required|Absent
`withheld_reason`|Absent|Absent|Absent|Absent|Required
`sent_at`|Absent|Absent|Required|Absent|Absent

Constraints:

1. `sent_at`, when present, is not earlier than `queued_at`.
2. `attempts` is 1 or more when `sent_at` or `failure` is present.

Rules:

1. A message is written in the transaction that commits the decision or withdrawal step that causes it. A message exists exactly when its cause committed.
2. One sender takes a pending message, or a transiently failed message whose next attempt is due, and records `processing` before attempting the send. It records the result as `sent`, `failed` with a `failure`, `withheld`, or `uncertain`. Processing left interrupted is unresolved, not automatically retried. The sender follows the [concurrency rules](../concurrency.md#conflicts-and-their-resolution) and is started by a systemd timer every 5 minutes.
3. A transient failure sets `failure` to `transient` and schedules `next_attempt_at` 15 minutes after the first failure, 30 minutes after the second, 60 after the third and 120 after the fourth. A permanent failure, or a fifth failed attempt, sets `failure` to `permanent`, clears `next_attempt_at` and signals the custodian ([health checks](../back-office.md#health-checks); [effects the project cannot undo](../deletion-lifecycle.md#effects-the-project-cannot-undo)).
4. A pending or failed message needs a recipient: an account reference or a `recipient_email`. When the account row is deleted and no `recipient_email` is held, the message is withheld with `recipient-erased`.
5. A recipient without a usable contact channel is withheld with `no-contact`, as the [moderation record](ModerationRecord.md) notice rule requires.
6. A crash or uncertain provider response can leave the outcome unknown. The custodian investigates an interrupted `processing` or `uncertain` message before deciding whether to resend it. A resend can produce a duplicate ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)).
7. `recipient_email` is kept only while the message can still be attempted: it is cleared when the message is sent, withheld or fails permanently.
8. Sent, withheld and permanently failed rows are deleted one year after `queued_at`, under `routine-case-retention` ([retention schedule](../retention.md), row 36).
9. A closure notice carries its `recipient_email`, because its account row is deleted in the same closure, and the notice is sent only after that commit.
10. Mail that carries a secret link is not queued. Sign-in, parental request and parental receipt mail are sent once, directly after the commit that causes them ([ADR 0045](../../decisions/0045-at-least-once-transactional-mail.md)).

## Notification risk frontier

The first release accepts that a crash or an uncertain provider response can leave a notice delayed and its outcome unknown until the custodian investigates. A manual resend can produce a duplicate, and the original outcome might remain unknowable. Provider acceptance is not proof that the recipient received or read the message.

This boundary does not accept silently treating an unknown outcome as a successful send, silently discarding an unresolved notice, or waiving applicable notification duties. Known transient failures are retried under the rules above. The custodian must be able to identify unresolved messages and act without handwritten SQL; monitoring must surface interrupted or uncertain work through a channel independent of the project's mail provider. Preserve the immediate external urgent-report alert, including when the back office is unavailable ([reports](../reports.md#what-a-report-triggers); [health checks](../back-office.md#health-checks)). Before launch, test the alert and operational response and review whether manual handling and its response times meet applicable notice obligations. The accepted delay is not a determination of legal compliance.
