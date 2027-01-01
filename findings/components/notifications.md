# Notifications component assessment

This is a nonbinding assessment of `app/notifications`, not an authorization to change binding documents or implementation. The public Project listed issue #48, the prototype audit, as In Progress when inspected. The assessment compares the component with [ADR 0045](../../docs/decisions/0045-at-least-once-transactional-mail.md), [ADR 0043](../../docs/decisions/0043-reviewable-bilingual-messages.md), the [outbox model](../../docs/specs/data-model/OutboxMessage.md), [concurrency](../../docs/specs/concurrency.md), and [invariant I18](../../docs/specs/invariants.md). Other components were inspected only at notification boundaries.

## Disposition

**Not ready for provisional freeze.** Replace or substantially revise the delivery state machine to meet the accepted outbox contract, then verify its callers and concurrency on PostgreSQL. Retain the useful atomic enqueue boundaries, explicit saved locales and whole-message templates where they meet their contracts. This recommendation is not approval for implementation or a change to the decisions.

## Findings

### Delivery can be lost permanently after a crash or transient error

[The sender](../../app/notifications/service.py) claims only `pending` rows and commits `claimed`. Exceptions and a zero return become `ambiguous`, and the [command](../../app/notifications/management/commands/deliver_outcomes.py) stops on a non-sent result. Manual investigation of an interrupted or uncertain send agrees with the selected direction, but new messages count attempts and classify two repairable pre-provider failures as transient; historical counts remain unknown. Other failures remain unclassified. The private back office can manually retry known transient failures with reliable attempt history below four attempts, recording a service-case history; the fifth-failure rule and permanent-failure signals are not implemented. Interrupted work also needs visible, independently alerted custodian follow-up without handwritten SQL. A non-sent oldest message stops the command before later messages are processed in that run.

### Recipient and lifecycle outcomes are incomplete

The model records recipient kind and distinguishes an erased recipient from an existing recipient without usable contact. Lifecycle records the corresponding unavailable or withheld outcome. Closure-notice recipient storage and clearing, complete failure classification and independent failure monitoring are not implemented, so OutboxMessage rules 3, 5, 7 and 9 remain incomplete. Search of application references found no cleanup of terminal outcome rows as required by rule 8. The model's five allowed templates do not cover the specified general withdrawal and closure notices; this is a bounded observation about this component, not a complete audit of those workflows. The unqueued `parental_expired_submission` template does not by itself implement the required submission-expiry notice; the expiry wrapper explicitly refuses never-published erasure pending recovery support.

### Lock order contradicts the concurrency specification

[Expiry orchestration](../../app/guestbook/parental_expiry.py) locks the edition gate before the testimony, although the specified lifecycle lock order puts the gate last. Notification completion now uses the composition callback to lock and recheck the moderation record before the outbox row. A future moderation-record deletion must use the same order before Django clears its references. The remaining gate-order conflict is not proof that a deadlock was observed; it requires a coordinated protocol across callers.

### Catalogue completeness and dispatch guarantees are not established

The four user-facing template names currently in the outcome model have paired French and English subject and body files, and account and reporter enqueue paths explicitly save their applicable locale. The urgent alert is an internal custodian message and has only English files; this review does not conclude it is covered by the user-facing bilingual requirement. `queue_outcome` supports only two names while other paths construct rows directly; no component test checks that every user-facing message has both complete template pairs, or that every send names a locale as I18 requires. A missing template is marked failed permanently by the sender. Review of other applications' direct secret-link sends and all required message types is outside this component boundary.

## Transaction and dependency contracts

- `queue_outcome`, `queue_moderation_statement` and `queue_notice_effects` require an existing database transaction. Enqueue failure can roll back the causing operation when callers propagate it. The expiry wrapper provides the outer transaction; moderation and report operations call the enqueue functions within their operation boundaries. This is a source inspection, not a complete proof of every path.
- `deliver_one` rejects an enclosing transaction; it commits a `SKIP LOCKED` claim, reads the recipient and related facts, sends outside the transaction, then separately commits the outcome and moderation status. Thus provider acceptance and database completion are not atomic. A provider acknowledgment is not receipt, and ADR 0045 explicitly accepts duplicates after a crash.
- The queue holds account, moderation and report references rather than parent addresses or bearer links. The actual content of moderation/report mail depends on the referenced rows at send time, and missing references prevent delivery. Whether all retention/deletion races and retained facts satisfy their upstream contracts remains unverified.
- Django's template loader, mail backend and database transaction APIs, and PostgreSQL `SKIP LOCKED` are the direct infrastructure dependencies. Django and psycopg are declared in `pyproject.toml`; settings select the backend and require SMTP configuration outside debug mode. No provider idempotency contract was verified. Post-commit attempts are implemented; independent operational alerting has not been demonstrated by this review.

## Checks and limits

- `uv run --locked ruff check app/notifications` and `uv run --locked ruff format --check app/notifications` exited 0; they check lint and formatting, not delivery behavior.
- `uv run --locked --env-file .env pytest app/notifications/tests -q` exited 0 with 11 tests passed, including atomic expiry enqueue and concurrent claim coverage. It does not test the specified known-failure retries or independent alerting and custodian investigation of uncertain sends. An initial run without the documented environment file exited 1 at setup because PostgreSQL received no password.
- Source inspection covered the notification files, templates, tests, direct enqueue callers, settings and declared dependencies. It did not exercise the real provider, delivery timer, retention job, full account closure or withdrawal, or every cross-component race. No runtime code was changed.
