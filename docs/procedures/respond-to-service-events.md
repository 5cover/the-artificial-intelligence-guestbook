# Respond to service events

Readiness: Draft. External provider instructions remain unverified.

## Inputs

The incoming submission, request, notice, report, advisory or alert; the relevant operational records; and the applicable protocol or specification.

## Steps

1. Identify the event and use the corresponding response below. Follow the linked protocol where one exists.
2. Record the outcome in the indicated record. If the response is incomplete, keep the required follow-up visible there.

Event|Response and success criterion|Output
-|-|-
New submission|Follow [moderate testimonies](moderate-testimonies.md) and give a statement of reasons where needed.|Moderation record
Withdrawal or other data-subject request|Answer within one month and complete the applicable procedure in the [deletion lifecycle](../specs/deletion-lifecycle.md).|Withdrawal request record, where applicable
Secret in a testimony or revision|Follow the [secret purge procedure](moderate-testimonies.md#a-testimony-contains-a-secret).|Moderation record and erase-on-restore journal
Notice or suspected illegal content|Follow the [illegal-content protocol](../operations/illegal-content.md).|Moderation record
Registrar or host abuse report|Answer the same day, within 24 hours at most.|Mailbox and domain record
Security advisory for the OS, database, framework or a dependency|Apply the security update or document the mitigation.|Commit or operations log
Health-check alert, such as a missed ping, a stuck outbox message, an open failed operation, backup age or a failed job ([health checks](../specs/back-office.md#health-checks)); or certificate or domain expiry, or error rate|Investigate and fix the cause. The alert closes when the health job passes again.|Operations log
Suspected personal data breach|Follow the breach response for #19, including CNIL notification within 72 hours where required and informing contributors where required.|Breach record

## Sources

[Data model](../specs/data-model.md), [deletion lifecycle](../specs/deletion-lifecycle.md), [illegal-content protocol](../operations/illegal-content.md), and [threat model](../specs/threat-model.md).
