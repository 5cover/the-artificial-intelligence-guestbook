# Reporting component review

{read: docs/specs/reports.md, docs/specs/data-model/Notice.md, docs/specs/concurrency.md, app/reports} This is an independent, nonbinding review of report intake, its dependencies and the report-facing back office. It does not authorize fixes or changes to binding documents. The public Project board was not verified; the linked [issue 41](https://github.com/5cover/the-artificial-intelligence-guestbook/issues/41) was read and is open. No prior findings or implementation reasoning were consulted.

## Provisional freeze readiness

{inferred: findings below, based on source inspection and the named test run} Not ready to freeze as a complete implementation of the reporting contract. Intake and urgent alert intent exist, but disposition, outcome communications, retention, alert coverage and required concurrency behavior remain incomplete or unproven. This is not a security certification or proof of behavior under concurrent load.

## Actual contract and boundaries

{read: app/reports/forms.py, app/reports/views.py, app/reports/operations.py, app/reports/models.py} The public form accepts one reason, grounds, good-faith checkbox and optional email, which is required except for CSAM. It directs contributors to their account and warns against knowingly false reports. POST submits against a public testimony. An anonymous CSAM notice enters review immediately; other submissions create a 24-hour pending record and return a random token whose SHA-256 digest is stored. The view sends the confirmation link synchronously after the transaction commits. Confirmation GET is read-only and POST consumes the pending record. The original form receipt time starts the case deadline, and the notice records confirmation time. No visibility or hold write occurs in these intake operations.

{read: app/reports/operations.py, app/accounts/rate_limits.py, app/notifications/service.py, app/backoffice/views.py} The submission transaction locks the edition gate and testimony, verifies the public projection, counts the keyed IP limit and writes a pending report or notice. Confirmation locks the gate, testimony and pending record, counts the keyed email limit, finds or creates an open case by testimony and case-insensitive reporter email, records the notice and queues effects. The testimony lock serializes matching intake paths; the pending row makes a confirmation single-use. The queue derives the maximum reason priority from notices and orders report cases by priority and deadline. Acknowledgements and urgent alerts are persisted as notification intents; urgent delivery is attempted after commit. The reporting component owns intake and notice creation, not the moderation decision or provider delivery.

## Findings

### High: review and resolution are not implemented end to end

{read: docs/specs/reports.md, app/backoffice/templates/backoffice/report_case.html, app/backoffice/views.py, app/reports/operations.py} The specification requires review of public and pending revisions, outcomes, reporter notification and redress, with one new case after a previous case closes. The report case template explicitly says decisions and closure are not yet available. The case detail exposes metadata and, on request, grounds and contact, but does not implement disposition or closure. Searches of application notice writes found creation but no notice outcome or outcome timestamp update. Thus an operator cannot complete this lifecycle through the reviewed surface, and the close-and-reopen behavior is not established. The specification also requires a daily non-urgent summary and a sudden-rise alert; no implementation for either was found in the application search.

### High: notice and pending report retention has no demonstrated scheduled mechanism

{read: docs/specs/retention.md, app/reports/operations.py} Retention rows 15 and 16 require deletion of notices according to category and case outcome. The application search found no notice deletion operation. `expire_pending_reports` deletes expired pending records but no caller was found in `app/`; expired grounds, email and token digest can therefore persist unless an external caller invokes it. Verify the complete scheduler and legal-category lifecycle before treating either retention obligation as satisfied.

### High: locks violate the specified concurrency contract

{read: docs/specs/concurrency.md, app/reports/operations.py, app/accounts/rate_limits.py} Both intake operations acquire the shared `EditionGate` before the testimony, whereas the required lock order puts the edition gate last and says different testimonies do not interact. This shared gate serializes unrelated reports and other gate users. The report rate limiter also takes PostgreSQL advisory transaction locks, explicitly prohibited by the concurrency principles. The source establishes a contract mismatch, not a demonstrated deadlock or an empirically measured performance impact. No two-connection test for report intake, matching cases, confirmation or limit contention was found in `app/reports/tests/`.

### Medium: confirmation does not recheck current publication

{read: docs/specs/reports.md, app/reports/operations.py} Submission checks the public projection under the gate, but confirmation locks the testimony without checking its current public status. A report submitted while public can enter the queue after the testimony is withdrawn or hidden. The specification says anyone can report a published testimony but does not explicitly settle whether a timely pending report must survive a later withdrawal; this is a contract ambiguity, not a proven defect. Do not silently choose the behavior.

### Medium: queue does not establish required interleaving

{read: docs/specs/reports.md, docs/specs/back-office.md, app/backoffice/views.py, app/backoffice/templates/backoffice/queue.html} Reports must precede ordinary reviews at the same priority, and the back-office spec defines a single priority order. Report cases are sorted internally, but the view supplies a separate candidates collection and report collection to the template, rather than a unified priority ordering. The tested presence of a case in the queue does not demonstrate the required cross-category ordering.

### Medium: limits and sensitive data depend on operational boundaries

{read: app/reports/views.py, app/accounts/rate_limits.py, app/reports/operations.py, app/notifications/service.py, docs/specs/retention.md} The IP limit uses `REMOTE_ADDR`, so its effectiveness depends on the deployed proxy supplying the actual client address safely. Tokens are bearer credentials embedded in URL paths, and grounds and reporter email are stored in pending records and notices. The retention schedule excludes tokens, emails, text and IP addresses from application logs; this review did not inspect deployed proxy or application logging configuration. The confirmation mail is sent after pending state commits, and a failed or uncertain send leaves that pending record and consumed IP allowance until cleanup. Urgent notification provider errors become ambiguous, not automatically retried; a queued intent and a provider acknowledgement are not proof that the custodian received the alert.

## Invariants and tests

{read: docs/specs/invariants.md, app/reports/tests/test_intake.py, app/reports/operations.py} I24 says reports neither automatically hide nor hold and counts never decide. Intake contains no such state write; tests check published state and contributor hiding after email submission, and published state and legal hold after anonymous CSAM. They do not prove all combinations, especially repeat and concurrent reports. I26 concerns case history separating attempts from completions without copying content. Intake creates a case and notice, not a case-history event; the reviewed test set does not establish I26 for subsequent report decisions. The urgent-alert test checks that grounds are not included in the alert body, not the entire case-history contract.

{verified: uv run --locked --env-file .env pytest app/reports/tests/test_intake.py -q} The command exited 0: 10 tests passed in 3.24 seconds. It covers basic confirmation, expiry, case reuse and escalation, sequential limits, urgent intent/delivery behavior and authenticated grounds disclosure. It does not test the built deployment, real mail provider or proxy, report disposition, retention scheduling, concurrent races, deadlocks, or full I24/I26. No runtime source was changed.
