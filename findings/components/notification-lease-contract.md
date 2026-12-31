# Notification completion and uncertainty assessment

## Authority and present state

This nonbinding assessment does not amend the specifications or approve implementation. The [ownership baseline](../../docs/memory/component-ownership-baseline.md) assigns delivery evidence to notifications and lifecycle completion to a composition-supplied callback inside the completion transaction. [ADR 0045](../../docs/decisions/0045-at-least-once-transactional-mail.md), the [outbox model](../../docs/specs/data-model/OutboxMessage.md) and [concurrency specification](../../docs/specs/concurrency.md) govern delivery and failure handling.

The current `OutcomeMessage` sender records a claim and treats an uncertain provider handoff as `ambiguous`, without automatic retry. It updates `ModerationRecord` itself. Its reported outcome is provider acceptance, not proof of receipt. It also serves report acknowledgements and urgent alerts, whose recipients are a notice contact and operator configuration, not necessarily an account. Their requirements cannot silently be discarded when reconciling the account-oriented outbox model.

## Handling and ownership

Only one attempt may process a particular message at a time; different messages may be sent concurrently. Known transient failures are surfaced for manual retry. An interrupted or uncertain send stays unresolved for custodian investigation before any resend, which can duplicate a message. The custodian needs a way to identify and act on unresolved work without handwritten SQL; independent monitoring must surface it and preserve the immediate external urgent-report alert when the back office is unavailable. Before launch, the alert and operational response require testing and the adequacy of response times against applicable notice obligations requires review. This does not establish legal compliance.

The cause and outbox message commit together. The provider call is outside the database transaction. A proposed completion coordinator records notification evidence and invokes the composition-supplied lifecycle callback in one transaction, after locking lifecycle rows and the outbox in the specified order. It must not recreate erased records or infer acceptance from a processing marker. A callback failure rolls back the local completion but cannot undo provider acceptance, so the resulting uncertainty needs investigation rather than automatic repetition.

## Open implementation questions

1. Establish how known failure attempts are counted without counting an interrupted or uncertain send as a known failed provider response. Preserve manual retry and the fifth-failure rule; automatic retry delays are no longer specified.
2. Settle how acceptance evidence and lifecycle completion are represented if completion fails or the lifecycle target is erased, including retention and deletion. The prototype's direct mutation of `ModerationRecord` is not the approved ownership boundary.
3. [Reports](../../docs/specs/reports.md) require acknowledgements and urgent alerts, including for anonymous urgent reports. Establish governed recipients, retention and failure signaling for notice contacts and configured operator addresses without silently dropping immediate external alerts.
4. Resolve the coordinated lock protocol against the [edition-gate inventory](edition-gate-lock-order.md), including lifecycle completion. Changing this sender alone does not establish system-wide deadlock freedom.

## Migration and verification

A forward migration must explicitly handle existing `pending`, `claimed`, `ambiguous`, `sent` and `failed` rows, preserve references and uniqueness, and avoid inventing historical attempt counts, failure categories or timestamps. `claimed` and `ambiguous` may already have reached the provider and need uncertainty preserved for investigation. The existing `failed` state combines causes and cannot safely be classified without evidence. The configured database was not inspected; the presence of these rows is unknown.

Future checks should cover transaction rollback, known-failure retries and alerting, an interruption before and after provider acceptance, manual investigation and permitted resend, recipient erasure, closure-address clearing, callback idempotence and lock ordering. Test report acknowledgements and immediate external urgent alerts, including an unavailable back office, and exercise a forward migration from populated historical states on a disposable database. None of these checks alone proves mailbox receipt or resolves legal applicability.
