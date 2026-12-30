# Check the live service

Readiness: Draft. External provider instructions remain unverified.

## Inputs

The external monitor's status and the health job's results ([health checks](../specs/back-office.md#health-checks)), retention job reports, registrar and host notification mailboxes, the back-office status summary, dependency update proposals, and DMARC reports.

## Daily

1. Check in the external monitor that the health job's last ping is recent and that no alert is open. Route any open alert to [event response](respond-to-service-events.md).
2. Check that the last retention run reported counts, not content, in the back-office status line.
3. Read the registrar and host notification mailboxes. Route abuse reports and operational alerts to [event response](respond-to-service-events.md).

## Weekly

1. Record the number of submissions and edits ready for ordinary pre-publication review and how long the oldest has been waiting. Compare both with previous weeks. If intake outpaces review and waits keep growing, lower the daily limit on first submissions or switch on the pause. A pause blocks first submissions only, never edits, hiding or withdrawal ([intake](../specs/back-office.md#intake)). The contribution page states it without promising a date. Switch it off when the queue is manageable again. Keep reports and privacy requests open. Do not promise a review date ([ADR 0031](../decisions/0031-no-public-moderation-turnaround-target.md)).
2. Review dependency update proposals. Merge them or record why they were deferred.

## Monthly

1. Read the aggregate reports using the [DMARC procedure](project-mailbox-and-dmarc.md#dmarc-aggregate-reports). Account for every sending source and investigate anomalies.

## Outputs and success

Jobs have reported results and failures are surfaced; notification mailboxes have been read; backlog and dependency proposals have been acted on as needed; DMARC sources are accounted for.

## Sources

[Continuity](../constitution/continuity.md), [retention schedule](../specs/retention.md), [threat model](../specs/threat-model.md), [ADR 0003](../decisions/0003-email-magic-link-auth.md), and [ADR 0015](../decisions/0015-backups-and-transactional-email.md).
