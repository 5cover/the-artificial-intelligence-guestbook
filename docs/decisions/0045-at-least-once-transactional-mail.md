# 0045. At-least-once delivery of transactional mail

Status: Accepted (2026-12-30)

Issue: none

## Context

Sign-in, parental confirmation, withdrawal and moderation notices are sent through a transactional mail provider after the decision that causes them is committed ([ModerationRecord](../specs/data-model/ModerationRecord.md)). The message is recorded in an outbox and sent with retry on failure. A process that stops after the provider accepts a message, and before the sent status is saved, will send the message again on recovery. Exactly-once delivery would need an idempotency key honoured by the provider end to end, and that has not been verified for the chosen provider.

## Decision

1. Notification delivery is at least once. A duplicate message is accepted as a possible outcome, and no workflow may depend on a message being delivered exactly once.
2. Each message type is checked for the effect of a duplicate. A duplicate sign-in link is harmless because a sign-in token is single-use ([SignInToken](../specs/data-model/SignInToken.md)). A duplicate notice repeats information the contributor already received.
3. Provider idempotency keys are used only after the provider's documentation confirms that they are supported for the message types in use.

## Consequences

- The outbox needs no exactly-once machinery, only a claim, a send attempt and a recorded outcome.
- The contributor may receive two identical emails after a crash. The notification wording must not imply that an action happened twice.
- Revisit if the provider documents idempotency for sending, or if a message type appears where a duplicate has a harmful effect.
