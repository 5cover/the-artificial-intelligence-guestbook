# Check the live service

Readiness: Draft. External provider instructions remain unverified.

## Inputs

Retention and backup job reports, registrar and host notification mailboxes, the moderation backlog, dependency update proposals, DMARC reports, and the maintained disposable-domain list.

## Daily

1. Check that the automated retention job reported counts, not content, and that failures raise alerts.
2. Once backup infrastructure is in service, check that the automated backup upload and age check report a successful upload less than 26 hours old.
3. Read the registrar and host notification mailboxes. Route abuse reports and operational alerts to [event response](respond-to-service-events.md).

## Weekly

1. Record the number of submissions and edits ready for ordinary pre-publication review and how long the oldest has been waiting. Compare both with previous weeks. If intake outpaces review and waits keep growing, lower the intake limit or temporarily pause new submissions. Tell contributors about a pause on the contribution page and resume intake when the queue is manageable again. Keep reports and privacy requests open. Do not promise a review date ([ADR 0031](../decisions/0031-no-public-moderation-turnaround-target.md)).
2. Review dependency update proposals. Merge them or record why they were deferred.

## Monthly

1. Read the aggregate reports using the [DMARC procedure](project-mailbox-and-dmarc.md#dmarc-aggregate-reports). Account for every sending source and investigate anomalies.
2. Refresh the disposable-domain blocklist from the maintained list and commit the update.

## Outputs and success

Jobs have reported results and failures are surfaced; notification mailboxes have been read; backlog and dependency proposals have been acted on as needed; DMARC sources are accounted for and the blocklist is current.

## Sources

[Continuity](../constitution/continuity.md), [retention schedule](../specs/retention.md), [threat model](../specs/threat-model.md), [ADR 0003](../decisions/0003-email-magic-link-auth.md), and [ADR 0015](../decisions/0015-backups-and-transactional-email.md).
