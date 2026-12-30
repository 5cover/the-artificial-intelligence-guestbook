# 0045. At-least-once delivery of transactional mail

## Context

Notices addressed to an account, such as withdrawal, moderation and closure notices, are written in the same transaction as the decision or step that causes them. They are sent through a transactional mail provider from an outbox, with retry on failure. A process that stops after the provider accepts a message, and before the sent status is saved, sends it again on recovery. Exactly-once delivery would need an idempotency key honoured by the provider end to end, and that has not been verified for the chosen provider.

Mail that carries a secret link cannot be retried from an outbox row without storing the link or the parent's address, which the deletion lifecycle and [ADR 0042](0042-parallel-parental-confirmation.md) forbid. Sign-in mail also goes to an address that has no account yet ([ADR 0036](0036-create-accounts-at-first-sign-in.md)), which an outbox row cannot address.

## Decision

1. Notification delivery is at least once. A duplicate message is accepted as a possible outcome, and no workflow may depend on a message being delivered exactly once.
2. Each message type is checked for the effect of a duplicate. A duplicate sign-in link is harmless because a sign-in token is single-use ([SignInToken](../specs/data-model/SignInToken.md)). A duplicate notice repeats information the contributor already received.
3. Provider idempotency keys are used only after the provider's documentation confirms that they are supported for the message types in use.
4. Mail that carries a secret link is sent once, directly after the commit that causes it, and is not queued. A failure is recorded in the case. The person recovers by asking again: a contributor resends a parental request from their account page ([ADR 0042](0042-parallel-parental-confirmation.md)), a parent who lost the receipt writes to the project, and a person who did not receive a sign-in link requests another.

## Consequences

- The outbox needs no exactly-once machinery, only a claim, a send attempt and a recorded outcome.
- The contributor may receive two identical emails after a crash. The notification wording must not imply that an action happened twice.
- A transient failure of a link mail is recovered by the person's own next request, so it can delay a sign-in or a parental confirmation.
- Revisit if the provider documents idempotency for sending, or if a message type appears where a duplicate has a harmful effect.
