# Private back office

This is the operator contract for [ADR 0034](../decisions/0034-private-back-office-and-action-history.md). It serves one custodian; it is not a general content-management system.

## Access and orientation

1. The back office has a separate HTTP listener bound to the production host's loopback interface, with no public reverse-proxy route or inbound firewall opening. The operator forwards a local loopback port to that listener over SSH and visits the forwarded local address. The [operating procedure](../procedures/operate-back-office.md) gives the connection shape; the deployment runbook must supply tested host, account and port values before public collection. The moderator signs in with a moderator account name and a TOTP code or a passkey, with no email step and no password ([ADR 0040](../decisions/0040-moderator-sign-in-without-email.md)), so a mail outage never blocks moderation. All actions require authorization again on submission. Domain tables in the Django admin are read-only.
2. The back office is a set of tabs ([layout](#layout)). A status line may show backup freshness and the last successful retention run. External alerts from the [health checks](#health-checks) report a site outage, a missed job and a failed check, including when the back office itself is unavailable.
3. Each card opens a case with its current state, safe identifiers, source, receipt time, deadline where applicable, and history. Never expose held content by default.

## Intake

The back office holds the intake controls: a configurable daily limit on first submissions and a manual switch that pauses them. Neither starts automatically. A pause or a reached limit blocks first submissions only, never edits, hiding or withdrawal, and the contribution page says that submissions are paused without promising a date ([ADR 0031](../decisions/0031-no-public-moderation-turnaround-target.md)). Changing either control is a named action recorded on a service case.

## Layout

Each tab is a split view: a single-column list of cards on the left, and the selected card's details and actions on the right. A card is one [OperatorCase](data-model/OperatorCase.md); an action moves it between tabs. A table is not used, because the many columns it would need dilute attention ([ADR 0039](../decisions/0039-staged-back-office-work.md)).

Tab|Contents
-|-
To do|Everything that needs the custodian, including failed operations
Awaiting contributor|Returned candidates, testimonies awaiting an edit and previously published testimonies whose current edit needs resubmission after a parental request expired
Awaiting parent|Approved candidates with a current parental request, with its status and expiry ([ParentalRequest](data-model/ParentalRequest.md))
Scheduled|[Deferred decisions](data-model/ModerationRecord.md#deferred-effects) and upcoming automated expiries, with their due dates
History|Closed cases, for their retention period

The Scheduled tab reads the same queries as the daily job ([retention schedule](retention.md#scheduled-jobs)), so what it shows is what will run.

An unresolved age-declaration review that still requires the custodian stays in To do even if the replacement edit is waiting for its parent or needs resubmission. Expiry is not a decision about the earlier consent.

Each card shows its kind, how long it has been waiting, its deadline where one applies, and a warning when it is late. Ordinary review has no deadline ([ADR 0031](../decisions/0031-no-public-moderation-turnaround-target.md)), so it shows waiting time only.

"To do" is ordered by priority level, then past deadline first, then nearest deadline, then longest waiting:

1. failed operations;
2. urgent reports and legal holds (child sexual abuse material, threats, doxxing);
3. privacy exposure: secrets, withdrawals and parental requests;
4. high-priority reports (about me, impersonation);
5. review requests;
6. other privacy requests, such as access;
7. normal reports;
8. submission and edit reviews;
9. low-priority reports.

## Applying decisions

1. Actions chosen on cards are staged during the session in a visible tray, each showing its target revision and its effect. The custodian applies the tray at the end of the session, or applies a single urgent action at once, such as a quarantine, a purge or a hide. Staged actions live in the server-side session; if it expires before they are applied, nothing was applied.
2. Each staged action runs as one domain operation, with the stale-candidate check made when it is applied. Each atomic database change has its own transaction; a multi-system operation may require several durable steps. One transaction for the whole tray is not used: unrelated testimonies gain nothing from all-or-nothing, and one candidate edited in the meantime would roll back a whole session.
3. Within one database transaction, commit the decision record, associated state change and pending statement email together. External effects do not roll back with that transaction. Order reversible work first where safe, but block affected output and write the erase-on-restore instruction before erasure ([deletion lifecycle](deletion-lifecycle.md#backups)). A job running every few minutes sends statement emails after commit from pending records. Retry only when the outcome and retry are known to be safe; an uncertain provider response requires investigation rather than an assumption that nothing was sent.
4. The result screen distinguishes completed, pending and failed work, and shows its current meaningful step, known outcome and next action. For work that must survive interruption or human follow-up, persist the current step before executing it; that marker does not prove whether the action happened. Advance only after its required success evidence is durable. Unexpected or ambiguous external failures remain visible for custodian investigation, with protective blocks retained. Only the final state asserts the operation's stated completion criteria. Do not expose each internal transaction failure to contributors as a separate outcome or report a pending request as completed.

## Moderation

1. Open a pending submission or edit from the queue. Show the exact candidate revision and the safe approved baseline, if one exists, with a readable difference. Show identity, disclosure and public metadata that would be published. Display any report and hold without opening restricted text automatically.
2. Choose approve, return for correction, final refusal, hide for correction, quarantine, lift hold, restrict account or lift restriction as permitted by the lifecycle. Give the rule and necessary guidance. Show the target and public effect before confirmation. The decision must verify that the candidate is still the latest; if the contributor changed it, refuse the action and reopen review. A refusal or removal shows the date its irreversible effect falls due ([deferred effects](data-model/ModerationRecord.md#deferred-effects)); until then the custodian can cancel it or apply it now. Registering a review request opens an `appeal` case on the same target, which suspends that effect until the case closes with one of those two operations.
3. Restricting an account refuses its pending candidate, if any, with the same rule, and the statement of reasons says the restriction lasts until lifted and how to ask for a review. There is no separate bulk tool: with one testimony per account, restricting the abusive accounts is the bulk action.
4. A secret purge is a separate named operation. It identifies affected revisions and derived copies without copying the secret into its history. It can block access immediately and queue an edition correction. Successful purge does not itself approve or reject a testimony.
5. Show the resulting testimony state, public eligibility, notification state and pending follow-up. A failed operation stays on the case for retry.
6. When a submitted edit triggers [age-declaration review](data-model/Testimony.md#conflicting-age-declaration), record the automatic hide on the review case as a system action, not a moderator decision. Show that the previous baseline is private and why. It may be explicitly restored only after the custodian resolves the conflict and finds the earlier consent and version still valid. If review shows that the problem affects a hosted edition too, use the separate privacy workflow instead of treating review of the edit as a correction to that edition.

## Privacy requests and edition corrections

1. The custodian reads every privacy email, including those that do not use the suggested template, and opens a case at its actual receipt time. Record the request type in plain terms, the affected testimony or edition, the response deadline, verification status and whether exposure needs immediate action. Do not copy unnecessary email contents into the case.
2. Use named actions to hide live content, verify a request, compile subject data ([access requests](#access-requests)), withdraw a testimony, close an account, disable an affected edition download, record a safe replacement or omission, publish a privacy revision, and close the case with a response. These actions use the same domain operations as self-service withdrawal; they do not edit rows directly. A request can remain open while an edition replacement or backup expiry is pending.
3. The case separates attempted actions from completed effects. It shows which live and hosted copies are blocked, which are corrected, what notification was sent, and what remains beyond project control. Do not mark completion merely because a job was queued.
4. Handle a narrower request under the [deletion lifecycle](deletion-lifecycle.md#testimony-withdrawal-procedure), or through another documented domain operation. If the requested correction cannot be completed without exposing unsafe material, keep affected output unavailable and escalate the case for review.

## Access requests

The named action "compile subject data" answers an access request (GDPR art. 15) without handwritten SQL. It is keyed by a verified account email and produces a ZIP archive that the custodian downloads through the tunnel.

1. The archive contains one JSON file per kind of record and a `README.txt` in the requester's interface language. The README says what each file is, and includes a data dictionary generated from the data model's field descriptions, policies and conceptual types, so the result is intelligible without the application.
2. It contains the account, the testimony and every retained revision (including a pending or returned candidate), the consent records, the moderation records and statements of reasons about them, the notices they filed as a reporter, and their identification records, and the notices sent to the account (outbox messages: message name, locale and times).
3. It excludes other people's data, notably the identity of a reporter in a notice about the requester's testimony (GDPR art. 15(4); reporters are not identified to contributors).
4. The case records the action and its outcome, never a copy. The custodian attaches the archive to the reply and deletes the local file; the mailbox copy is deleted with the correspondence when the request completes (retention row 24).

A third party's request, for example from someone named in a testimony, is located by public ID and answered manually.

## Action history and retention

Every consequential action leaves actor, UTC time, action, safe target identifier, rule or request reference, outcome and remaining work on its [OperatorCase](data-model/OperatorCase.md). Moderation decisions, withdrawals and notices are recorded in their own objects and linked from the case; the case's events record only operations without a record of their own, such as job runs, edition operations, failed attempts and retries. A failure and a retry are separate events on the same case. Do not duplicate testimony text, erased values, secrets or email bodies. The current state is displayed separately from the history, so a recorded click never implies that the operation succeeded. Keep each case only for the applicable period in the [retention schedule](retention.md); minimal evidence may remain after the detailed case is erased. There is no permanent global audit log.

Scheduled retention, backup, edition and outbox jobs record results and failures with enough identifiers to locate failed work while the case is active, without preserving deleted content. Rare recovery operations use documented project commands and write a procedure report. Neither the workbench nor an operator command requires handwritten SQL in production.

## Health checks

1. A health job runs every 5 minutes on a systemd timer, next to the outbox sender. When every check passes, it sends a success ping to an external monitor. Otherwise it sends a failure signal naming the checks that failed, with no content. The checks are: no pending outbox message is older than 30 minutes; no outbox send is uncertain or interrupted; no operator case has an open failed operation; the last successful backup upload and the last retention run are each less than 26 hours old, the backup check applying once backup infrastructure is in service.
2. The monitor is a separate provider, not hosted on the production host. It allows a grace period of about 15 minutes, and a missed ping is an alert, so an outage of the host, the database or the health job itself also alerts. Its alerts reach the custodian through a channel that does not depend on the project's mail provider ([ADR 0012](../decisions/0012-project-mailbox.md)). Each provider capability is checked against its documentation before it is configured; this specification does not name a provider. The monitor is a processor for the custodian's contact and the health signals, and is listed in the processing register.
3. A permanent mail failure is signalled by the sender when it records the failure, not by the health job. A state check would need an acknowledgement that the data model does not hold. The signal names the message, never the recipient.
4. Each job and the outbox sender record their outcomes in the object they own: outbox rows, operator case events and the application's error log under the [logging rules](threat-model.md#data-leaving-the-system). Responding to alerts follows [respond to service events](../procedures/respond-to-service-events.md). The succession arrangements name a fallback contact for alerts.
5. This design does not alert on a single failed request, nor on a write path that fails every time without any job failing, such as a submission that rolls back on each attempt. Those appear in the application log and, where an operation was involved, in its case. A server-error rate alert is added once the service has public traffic.
