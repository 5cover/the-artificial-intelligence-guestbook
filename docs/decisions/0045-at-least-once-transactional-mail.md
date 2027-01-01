# 0045. Transactional mail and uncertain outcomes

## Context

Account notices, report acknowledgements and urgent custodian alerts are written in the same transaction as the decision, step or report that causes them. They are sent through a transactional mail provider from one outbox. Report acknowledgements use the notice's contact and urgent alerts use the configured custodian address; neither copies that address into the outbox. A process can stop after the provider accepts a message and before the outcome is saved, leaving the outcome uncertain.

Mail that carries a secret link cannot be retried from an outbox row without storing the link or the parent's address, which the deletion lifecycle and [ADR 0042](0042-parallel-parental-confirmation.md) forbid. Sign-in mail also goes to an address that has no account yet ([ADR 0036](0036-create-accounts-at-first-sign-in.md)), which an outbox row cannot address.

## Decision

1. The application attempts each outbox notice immediately after commit; there is no separate scheduled sender. A known transient failure is surfaced to the custodian for manual retry according to the outbox rules. An interrupted or uncertain send requires custodian investigation before a resend; it is not automatically reclaimed or assumed successful. A duplicate message is an accepted possible outcome and no workflow may depend on exactly-once delivery.
2. Each message type is checked for the effect of a duplicate. A duplicate sign-in link is harmless because a sign-in token is single-use ([SignInToken](../specs/data-model/SignInToken.md)). A duplicate notice repeats information the contributor already received.
3. Provider idempotency keys are used only after the provider's documentation confirms that they are supported for the message types in use.
4. Mail that carries a secret link is sent once, directly after the commit that causes it, and is not queued. A failure is recorded in the case. The person recovers by asking again: a contributor resends a parental request from their account page ([ADR 0042](0042-parallel-parental-confirmation.md)), a parent who lost the receipt writes to the project, and a person who did not receive a sign-in link requests another.

## Consequences

- An interrupted send can remain unresolved until the custodian acts. Independent monitoring and the applicable urgent-alert and notice requirements continue to apply; the [notification risk frontier](../specs/launch-risk-frontier.md#notifications) states the accepted limits.
- The contributor may receive two identical emails after a manual resend. The notification wording must not imply that an action happened twice.
- A transient failure of a link mail is recovered by the person's own next request, so it can delay a sign-in or a parental confirmation.
- Revisit if the provider documents idempotency for sending, or if a message type appears where a duplicate has a harmful effect.
