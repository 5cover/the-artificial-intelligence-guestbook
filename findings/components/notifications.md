# Notifications component assessment

This is a nonbinding assessment of `app/notifications`, not an authorization to change binding documents or implementation. The public Project listed issue #48, the prototype audit, as In Progress when inspected. The assessment compares the component with [ADR 0045](../../docs/decisions/0045-at-least-once-transactional-mail.md), [ADR 0043](../../docs/decisions/0043-reviewable-bilingual-messages.md), the [outbox model](../../docs/specs/data-model/OutboxMessage.md), [concurrency](../../docs/specs/concurrency.md), and [invariant I18](../../docs/specs/invariants.md). Other components were inspected only at notification boundaries.

## Disposition

**Not ready for provisional freeze.** Replace or substantially revise the delivery state machine to meet the accepted outbox contract, then verify its callers and concurrency on PostgreSQL. Retain the useful atomic enqueue boundaries, explicit saved locales and whole-message templates where they meet their contracts. This recommendation is not approval for implementation or a change to the decisions.

## Findings

### Delivery can be lost permanently after a crash or transient error

[The sender](../../app/notifications/service.py) claims only `pending` rows, commits `claimed`, and never reclaims them. Exceptions and a zero return become `ambiguous`, also never selected again; the [command](../../app/notifications/management/commands/deliver_outcomes.py) stops on a non-sent result. A crash even before handoff leaves a claim indefinitely, and an uncertain or transient failure is not retried. The [model](../../app/notifications/models.py) has no lease expiry, retry time, attempt count or transient/permanent classification. This contradicts ADR 0045, concurrency conflict 7 and OutboxMessage rules 2, 3 and 6. The existing test explicitly expects no retry, so passing it would not establish the binding guarantee. A non-sent oldest message also stops the command before later messages are processed in that run.

### Recipient and lifecycle outcomes are incomplete

The model has no closure-notice recipient, withheld state or reason, and the sender marks a missing recipient `failed` instead of `withheld`. It cannot satisfy OutboxMessage rules 4, 5, 7 and 9 or distinguish a deleted recipient from no contact. Search of application references found no cleanup of terminal outcome rows as required by rule 8. The model's five allowed templates do not cover the specified general withdrawal and closure notices; this is a bounded observation about this component, not a complete audit of those workflows. The unqueued `parental_expired_submission` template does not by itself implement the required submission-expiry notice; the expiry wrapper explicitly refuses never-published erasure pending recovery support.

### Lock order contradicts the concurrency specification

[Expiry orchestration](../../app/notifications/parental_expiry.py) locks the edition gate before the testimony, although the specified lifecycle lock order puts the gate last. `_finish` locks the outbox row and then updates the moderation record, acquiring a write lock in the reverse of the specified moderation-record-before-outbox order. These are concrete order violations, not proof that a deadlock was observed. Concurrent callers and lock acquisition must be tested in both orders after correction.

### Catalogue completeness and dispatch guarantees are not established

The four user-facing template names currently in the outcome model have paired French and English subject and body files, and account and reporter enqueue paths explicitly save their applicable locale. The urgent alert is an internal custodian message and has only English files; this review does not conclude it is covered by the user-facing bilingual requirement. `queue_outcome` supports only two names while other paths construct rows directly; no component test checks that every user-facing message has both complete template pairs, or that every send names a locale as I18 requires. A missing template is marked failed permanently by the sender. Review of other applications' direct secret-link sends and all required message types is outside this component boundary.

## Transaction and dependency contracts

- `queue_outcome`, `queue_moderation_statement` and `queue_notice_effects` require an existing database transaction. Enqueue failure can roll back the causing operation when callers propagate it. The expiry wrapper provides the outer transaction; moderation and report operations call the enqueue functions within their operation boundaries. This is a source inspection, not a complete proof of every path.
- `deliver_one` rejects an enclosing transaction; it commits a `SKIP LOCKED` claim, reads the recipient and related facts, sends outside the transaction, then separately commits the outcome and moderation status. Thus provider acceptance and database completion are not atomic. A provider acknowledgment is not receipt, and ADR 0045 explicitly accepts duplicates after a crash.
- The queue holds account, moderation and report references rather than parent addresses or bearer links. The actual content of moderation/report mail depends on the referenced rows at send time, and missing references prevent delivery. Whether all retention/deletion races and retained facts satisfy their upstream contracts remains unverified.
- Django's template loader, mail backend and database transaction APIs, and PostgreSQL `SKIP LOCKED` are the direct infrastructure dependencies. Django and psycopg are declared in `pyproject.toml`; settings select the backend and require SMTP configuration outside debug mode. No provider idempotency contract was verified. The specified five-minute systemd timer and operational alerting were not demonstrated by this component review.

## Checks and limits

- `uv run --locked ruff check app/notifications` and `uv run --locked ruff format --check app/notifications` exited 0; they check lint and formatting, not delivery behavior.
- `uv run --locked --env-file .env pytest app/notifications/tests -q` exited 0 with 11 tests passed, including atomic expiry enqueue and concurrent claim coverage. It does not test lease recovery or the specified retries; one test instead requires no retry. An initial run without the documented environment file exited 1 at setup because PostgreSQL received no password.
- Source inspection covered the notification files, templates, tests, direct enqueue callers, settings and declared dependencies. It did not exercise the real provider, delivery timer, retention job, full account closure or withdrawal, or every cross-component race. No runtime code was changed.
