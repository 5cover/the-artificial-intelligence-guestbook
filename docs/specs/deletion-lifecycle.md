# Withdrawal and deletion lifecycle

Issue: #16

Basis: [deletion philosophy](../constitution/deletion-philosophy.md); [archival model](../constitution/archival-model.md); plan sections 20 to 22; [data model](data-model.md); [identifiers](identifiers.md#http-semantics-by-testimony-state); [threat model](threat-model.md); [legal research](../research/legal-landscape.md), sections 4, 6, 10 and 12.

The goal is that deletion is a procedure, not an investigation (deletion philosophy, principle 3). This document lists every place personal data can live, what removes it from each, and how long that takes.

## Requests

Request|Who|Scope
-|-|-
Withdraw a testimony|The contributor|The testimony, its versions, identity, disclosure, structured fields and active consent data, except minimal time-limited evidence. Immediate self-service withdrawal is available.
Correct or erase narrower information|The contributor or another data subject|Request by email or the general privacy path. Use a new revision and, if a hosted edition still exposes the information, a privacy correction or omission. No field-by-field self-service UI is required.
Close the account|The contributor|The account's testimony (withdrawn as above), then the account
Removal after a notice or a later finding|The moderator|As a testimony withdrawal, after the testimony has been hidden for the review window, unless the illegal-content protocol authorizes immediate disposal ([deferred effects](data-model/ModerationRecord.md#deferred-effects)); the cause is recorded privately
Erasure of data collected from a minor|The contributor, as a minor or later as an adult|As a testimony withdrawal, handled "dans les meilleurs délais" (Loi I&L art. 51 II, [legal research on minors](../research/legal-landscape.md#minors-gdpr-art-8-loi-il-arts-45-and-51)). No adult's approval is needed.
Withdraw parental authorization|The parent of a contributor who declared under 16|As a testimony withdrawal, verified by the withdrawal link in the parent's confirmation receipt. A parent who writes to the project instead has the testimony hidden at once, and the contributor is asked through the account email ([ConsentRecord](data-model/ConsentRecord.md), constraint 5). If the current approved revision is self-consented at 16 or over, only the hosted editions that captured parental-path revisions are corrected.
Other data-subject rights|Anyone|Access, rectification and objection follow the documented privacy request path; no template wording is mandatory. An access request is answered with the archive of the back office's [compile subject data](back-office.md#access-requests) action.

Verify a contributor request through a magic link to the current account email. Self-service withdrawal and account closure require that verification at the time of the request: a fresh magic link, or a sign-in within the last 15 minutes. An older session is not enough for an irreversible request. Hiding needs only a signed-in session and takes effect at once ([Contributor hiding](data-model/Testimony.md#contributor-hiding)). Account closure withdraws the testimony in the first release, so there is no detached published testimony requiring a separate recovery credential. For another data subject's request, use only proportionate verification appropriate to the requested disclosure or change; do not ask for identity documents by default. A request that cannot be verified still receives a reasoned response within the deadline.

Facts that are public, or that an impostor could reconstruct, such as the text, the display name or the publication date, never count as proof. The exact submission time is not used either: contributors do not remember it, and it would only reward whoever guesses.

Deadline: without undue delay and within one month of receipt (GDPR art. 12(3), to be confirmed in the request procedure). Target for the automated steps of [Testimony withdrawal procedure](#testimony-withdrawal-procedure): immediate.

1. A request record is opened on receipt, with its deadline. The contributor receives a written answer within the deadline even when the deletion is automatic, and any extension is recorded with its reason. Automatic deletion does not replace the answer: the CNIL's 2026 sanction against Extia concerned late replies and undocumented retention ([privacy research](../research/privacy-failures.md), R16.1).
2. A person who contributed as a minor can withdraw alone. Their withdrawal prevails over a parent's earlier consent, and no adult's approval is asked ([privacy research](../research/privacy-failures.md), R17.5).
3. Identity documents are never requested by default. Any that arrive anyway, in the mailbox or elsewhere, are deleted under the same request record (R16.7).

## Inventory of places

\#|Place|What it may hold|Under project control|Removed by|Delay
-|-|-|-|-|-
1|PostgreSQL rows|Everything in the data model|Yes|Deletion job ([Testimony withdrawal procedure](#testimony-withdrawal-procedure), step 2)|Immediate
2|PostgreSQL storage remnants|Dead row versions and WAL segments still on disk|Yes|Normal autovacuum and WAL recycling|Hours to days. Remnants are unreadable from a detached disk only if the volume is encrypted at rest, which the pre-launch review checks.
3|Search vectors|Derived text|Yes|Derived in the database, so deleted with the row|Immediate
4|Public pages and data|Live testimony page, listings, search and data response|Yes|Public eligibility check on every response; invalidate any deployed derivative|Immediate
5|Hosted editions|Edition packages served for download|Yes|Disable an unsafe package immediately, then issue a privacy revision ([Privacy revisions of editions](#privacy-revisions-of-editions))|Access blocked immediately; replacement within the request deadline
6|Withdrawal list|Public IDs of withdrawn testimonies|Yes|Not removed: it is the mechanism ([Withdrawal list and mirrors](#withdrawal-list-and-mirrors))|Updated immediately
7|Back-office case history|Safe identifiers and action outcomes, never erased content|Yes|Retention schedule, row 34|At linked case expiry
8|Backups|Database dumps and file backups, encrypted|Yes|Expiry by rotation, plus erase-on-restore ([Backups](#backups))|At most [`backup-retention`](data-model.md#named-durations) (ADR 0015)
9|Application and proxy logs|Named events and proxy paths without query strings, with the public ID and timestamps; no IP address in any form; never text, emails or tokens|Yes|Log rotation; nothing is removed from logs by content, so prevention at the source is the control ([threat model](threat-model.md#data-leaving-the-system))|Retention schedule (#18)
10|Email provider|The account email and message metadata for sign-in and notification emails|Under contract (processor)|The provider's retention, set in the DPA|Per provider (#10)
11|Project mailbox|Correspondence with the contributor about the request|Yes|Deleted when the request is complete, except the minimal evidence record|Upon completion
12|Custodian's own devices|The mail client's synced copy of the project mailbox (IMAP), and an access-request archive between its download and its sending ([back office](back-office.md#access-requests)); otherwise nothing by policy, with no local exports or copies of unpublished content|Yes|Deletion on the server over IMAP, which the client mirrors; the access-request archive is deleted once attached to the reply; the disk is encrypted ([mailbox procedure](../procedures/project-mailbox-and-dmarc.md#rules-for-the-custodians-computer))|At the next sync; the archive once sent
13|Search engines|Cached copies and snippets|No|The 410 response, plus removal requests through the engines' own tools|Days to weeks, not guaranteed
14|Web archives (Internet Archive, BnF dépôt légal)|Captures of published pages|No|Exclusion request where the archive offers one. The BnF's handling of erasure is unverified ([domain research](../research/domain-and-persistence.md)).|Not guaranteed
15|Third-party mirrors and downloads of editions|Full editions|No|The withdrawal list, and notification of known mirrors ([Withdrawal list and mirrors](#withdrawal-list-and-mirrors))|Not guaranteed
16|Off-server erase-on-restore journal|Internal identifiers of erased targets and of restrictions in force, the public-ID high-water mark and per-testimony public revision floors|Yes|Pruning after affected backups expire ([Backups](#backups))|Erasure metadata until no restorable backup can undo the erasure; allocation floors remain in the current state
17|Contributor's browser|An autosaved, never submitted draft ([ADR 0035](../decisions/0035-browser-only-drafts.md))|No: never sent to the project|Deleted on submission, by the discard button, or by the form 7 days after its last change|At most 7 days after the last change, once the form loads again
18|Outbox messages|Account-addressed notices; for a closure notice, the recipient address until it is sent, withheld or fails permanently|Yes|Address cleared on send, withholding or permanent failure; rows deleted one year after queueing ([OutboxMessage](data-model/OutboxMessage.md), rules 7 and 8)|At send; rows at one year

Places 13 to 15 are outside the project's control. Place 17 never reaches the project and holds nothing about a submitted testimony. Contributors are told so before they submit (deletion philosophy, principle 6), using the wording drafted in the [legal research on withdrawal and archival editions](../research/legal-landscape.md#right-to-erasure-withdrawal-and-archival-editions).

## Effects the project cannot undo

Some effects leave the project and cannot be reversed by it: a sent email, an edition package already downloaded, a copy held by a search engine, or a deletion request that a provider has accepted. Each such effect is recorded with its time and its result, and is linked to the case that caused it.

The custodian is warned at once when an external effect was not intended, when it was repeated beyond its recorded attempts, or when its result is unknown. The warning names the effect and states what cannot be undone, so the custodian can decide on a remedy, such as a clarifying email to the recipient. A recorded success is not evidence that an unintended effect was correct. The warning is how the custodian learns of an effect the system did not expect.

Repeated attempts of an external effect are bounded by a recorded limit, and reaching that limit is itself a warning.

## Testimony withdrawal procedure

On a verified withdrawal, first disable affected hosted edition downloads and record the erasure in the journal ([Backups](#backups)). Then the domain operation runs these steps. A verified withdrawal request cannot be cancelled; a legal hold remains independent and may defer erasure under its applicable rules. Keep protective restrictions in place while the request or a failure is unresolved. The back office shows the current step, result and any failed follow-up in the same case ([back office](back-office.md)). An interruption cannot leave the previously hosted package downloadable.

1. Set the testimony to `withdrawn` and create the tombstone. From this moment the URL answers 410 with the tombstone, and no listing, search or feed includes the testimony.
2. Delete the text versions, public identity, authorship disclosure and structured fields, in the [erase order](#erase-order). Reduce the consent record to the minimum evidence required by the [retention schedule](retention.md), row 12. Clear the testimony row's fields according to the Withdrawn column in [Testimony](data-model/Testimony.md). Keep the moderation records ([ModerationRecord](data-model/ModerationRecord.md)) and the notices about the testimony only for their periods in the [retention schedule](retention.md), rows 14 to 16, then delete them.
3. Invalidate any affected public derivative, and verify that the page, data URL, listings and search no longer expose the content. A failed invalidation keeps the case open and blocks affected output.
4. Add the public ID to the withdrawal list, with the editions that contain it.
5. Confirm that every hosted edition containing the testimony remains unavailable, then schedule its privacy revision ([Privacy revisions of editions](#privacy-revisions-of-editions)).
6. Verify that the journal record of the erasure is durable ([Backups](#backups)).
7. File removal requests with major search engines for the URL if it was indexed, and with the Internet Archive if it holds captures. These are manual steps for the custodian, listed in the job's output.
8. The custodian may write to registered mirror contacts ([Withdrawal list and mirrors](#withdrawal-list-and-mirrors)) and lists each message in the job output. This step is manual and is not part of completion.
9. Acknowledge that live and hosted exposure is blocked. Keep the case open while a privacy revision or notification remains pending. Once project-controlled copies are corrected, confirm completion to the contributor, including what could not be guaranteed (places 13 to 15), then delete the correspondence (place 11).
10. At completion keep the evidence record: `public_id` and `completed_at`, with no account link. No age flag is kept: every erasure is handled at once without waiting for age evidence, which is what Loi I&L art. 51 II asks for people who were minors at collection ([WithdrawalRequest](data-model/WithdrawalRequest.md)).

For a narrower correction, first block any affected public output, then publish an approved safe revision or omit the affected testimony and replace affected hosted editions. Record the request, verification, decision and follow-up in the back office. A new live revision does not silently rewrite an edition. Record the erasure in the journal before it commits.

Account closure runs the testimony withdrawal procedure, then writes the account's [IdentificationRecord](data-model/IdentificationRecord.md), and deletes the account row as the final phase. While a legal hold keeps the testimony, the account is `held` and these steps wait for the hold to end ([Account](data-model/Account.md)). Where a hold applies, the written answer to the closure request follows [Informing the contributor, and when not to](../operations/illegal-content.md#informing-the-contributor-and-when-not-to). Content operation records were already written with each operation. The account email expires five years after closure; the other covered categories follow their own clocks ([ADR 0021](../decisions/0021-hosting-identification-data-retention.md)). The closure and erasure confirmations explain what was deleted, what was retained, and why. The restricted data must not be used for sign-in or moderation.

## Erase order

This order applies to every removal of a testimony's rows: a withdrawal, or the erasure of a never-published submission. It runs only when no legal hold is active ([Testimony](data-model/Testimony.md), constraint 1), except a disposal that the illegal-content protocol authorizes, which waits while an authority has asked for preservation ([ModerationRecord](data-model/ModerationRecord.md#deferred-effects)). The references between the rows are restrictive unless they are declared `nullify`, so a row can be deleted only after the rows that point to it. Step 2 of the withdrawal procedure runs this order; the other data-model pages refer here rather than stating their own order.

1. Clear `Testimony.archived_revision`.
2. Delete the `ParentalRequest` rows for the testimony's revisions.
3. Delete the testimony's `ConsentRecord` rows, or for a published testimony reduce them to the evidence that the retention schedule keeps.
4. Clear `Revision.review_record`, the `ModerationRecord.testimony` and `ModerationRecord.purged_revisions` references, and the `WithdrawalRequest.testimony` link, unless an open case or legal hold still requires them.
5. Delete the `Revision` rows. Their nullable references in `ConsentRecord`, `ModerationRecord` and `OperatorCase` are cleared by the database.
6. Delete the `Testimony` row, unless a published testimony keeps its reduced row as the tombstone.

## Privacy revisions of editions

1. A privacy revision of edition `Y.n` is edition `Y.(n+1)`: the frozen edition with only authorized corrections and their derived renderings changed. A complete withdrawal replaces the testimony with a tombstone and a changelog entry stating the reason, privacy correction, and the number of withdrawals, not their identities ([archival model](../constitution/archival-model.md), principle 7). For a narrower correction or [secret purge](../procedures/moderate-testimonies.md#a-testimony-contains-a-secret), use a safe approved contributor revision where available; otherwise omit the testimony until a safe replacement is available. Do not publish a withdrawal tombstone or withdrawal-list entry unless the testimony was actually withdrawn.
2. An affected hosted download is unavailable immediately. Replacements can be batched, but the verified request must be answered within its applicable deadline, with the remaining work and external-copy limits explained. A batch schedule never permits continued hosting of unsafe content.
3. The superseded package is deleted from project hosting when the revision is published. Its checksums stay listed, so mirrors can recognize which version they hold.
4. Packaging details (BagIt and privacy-revision packaging) belong to the archive format (#13).

## Withdrawal list and mirrors

1. The project publishes a machine-readable withdrawal list at a permanent URL, with one entry per withdrawn testimony: `public_id` and the edition IDs that contained it. It contains nothing else ([WithdrawalRequest](data-model/WithdrawalRequest.md)).
2. The format is defined in the archive format (#13). It is also included in every edition, so that a mirror can apply it offline.
3. Mirror operators may register a contact address with the project to be notified. The registry of mirrors is private operational data.
4. The archive documentation and each edition's README ask mirror operators to apply the withdrawal list. The project does not claim it can enforce this (archival model, principle 9).

## Backups

1. Backups rotate (ADR 0015) so that none is older than the [`backup-retention`](data-model.md#named-durations) window. A withdrawn testimony disappears from all backups within that window after withdrawal. The window is [`backup-retention`](data-model.md#named-durations), and the compliance-mode object lock of [ADR 0015](../decisions/0015-backups-and-transactional-email.md) holds each backup for that window. Each daily backup is immutable for that window, even against a compromised server, and expires when its lock ends. The window is published in the privacy notice. The tradeoff is recovery depth (60 or 90 days would allow later detection of corruption) against how long withdrawn data persists.
2. Recovery log: one encrypted logical log kept with the backup provider, separate from snapshots and recoverable without the application server ([ADR 0022](../decisions/0022-restore-journal-and-closed-case-deletion.md)). Typed records contain only the identifiers and facts needed for recovery, never erased values, testimony text or account email. Provider-managed backups or object versions do not constitute a second authoritative log.
   - Authorized erasure records identify the target and scope, including withdrawals, cancellation, refusal and expiry of never-published submissions, narrower corrections, account closure, deletion of closed illegal-content files and secret purges. Account-only and closed-case targets are identified separately when applicable.
   - Protective records identify restrictions and their lifting, including hides, holds, withdrawals and privacy corrections.
   - Allocation records preserve public testimony IDs and public revision numbers per testimony. After restore, allocation exceeds the recorded public-ID high-water mark and each applicable public revision floor without lowering a higher restored value.
   1. Timing. Durably record an authorized erasure before its database commit, and a restriction or allocation before the protected action is acknowledged or exposed. Record a restriction lifting after the database commit, so a failed commit does not lift it in recovery. A failed or uncertain write is not proof that no record was written. Do not claim success or reopen affected output on an unresolved write. A record is not authority to disregard a hold or perform an action outside its authorized scope.
   2. Restore offline. Independently recover the log and check that it is the intended current copy as far as the chosen storage and operational evidence establish. Reconcile its records with the restored database and hosted artifacts: apply authorized erasures, retain applicable restrictions and holds, and preserve allocation floors. Investigate uncertain authorization, scope or action outcome; do not assume that an uncertain operation committed or did not commit. Do not undo a later lawful edit. Keep affected hosted editions unavailable until privacy status is reconciled; if a correction cannot safely be rebuilt, retain unavailability or, where authorized, omit the testimony in a privacy revision. A missing, unreadable or known-incomplete log, ambiguous target or unresolved hold blocks the affected action and, when safe public operation cannot be established, reopening. Record the reconciliation outcome without erased content.
   3. Retain erasure metadata until no restorable backup can reintroduce the erased data. Retain restriction and lifting records as needed to reconcile current protections against every restorable backup, and retain allocation floors without lowering or removing them. Keep journal keys and recovery access available independently of the original server. The runtime journal decryption key is separate from the offline backup decryption key, with an independent recovery copy separately from the server ([ADR 0022](../decisions/0022-restore-journal-and-closed-case-deletion.md)).
   4. Select and test a storage and write method that protects the log from disclosure and accidental alteration and supports these timing and recovery requirements. Document the evidence used to assess currency and its limits under the [recovery risk frontier](#recovery-risk-frontier).
3. Backups are encrypted client-side ([threat model](threat-model.md#backups-and-editions)). Their keys are part of the succession arrangements (#33).
4. Before reopening after a restore, verify that closed accounts are not reactivated and that required identification records remain available in the restricted store until their original deadlines. Delete expired records recovered from backup without resetting their clocks.

## Recovery risk frontier

The first release must recover from ordinary server loss without knowingly restoring a withdrawn testimony, exposing restricted content or reusing an issued public testimony ID or revision number. The independently recoverable log and offline reconciliation in [Backups](#backups) serve this purpose. The custodian must be able to understand, rehearse and carry out recovery; a general automatic replay engine is not required.

The accepted recovery boundary includes these losses and limits:

- Submissions, edits, identification evidence and other data created after the last usable backup may be lost. A successful daily backup targets up to one day of loss; an older or unusable backup can mean more. The log does not reconstruct missing identification records. Whether this recovery-point risk meets applicable identification-record retention duties remains for pre-launch legal review; this boundary does not decide legal compliance.
- Recovery can require manual investigation and extended downtime. An ambiguous or exceptional case can keep the service offline or an affected edition unavailable. An authorized rare correction that cannot safely be reconstructed is handled manually, with the affected output unavailable.
- A safe edition replacement or later lawful edit created after the backup may be lost. Where authorized, a privacy revision may omit the affected testimony instead of reconstructing a missing replacement.
- A syntactically valid but stale log may omit an unknown later record. The selected storage and recovery procedure must state the evidence of currency and its limits. There is no promise to detect every silent provider omission, simultaneous failure or loss of both independent copies; a hash chain alone cannot prove that a later suffix is not missing.

This boundary does not accept knowingly republishing withdrawn or restricted content, disregarding an active hold, reusing a recorded public testimony ID or revision number, or claiming successful recovery when required information is known to be missing. It does not permit erased content in the log, waive deletion across project-controlled copies or the backup expiry window, or replace the required pre-launch and periodic deletion and recovery tests. The constitution and applicable law remain binding.

Add a recovery mechanism only when it addresses a concrete failure within this boundary or meets a binding requirement or applicable law, and is proportionate to its implementation, testing and ongoing custodial cost. Document what it protects and what remains lost if it fails. Prefer a manual procedure and temporary unavailability when those meet the objective; do not automate every imaginable failure. This test does not authorize noncompliance with a binding rule.

## Testing and drills

1. Automated tests withdraw a published fixture testimony and assert the applicable outcomes for the application-controlled places:
   - the testimony content, identity, disclosure and structured fields are gone from the database, and consent is reduced to permitted evidence;
   - its URL answers 410 with the content-free tombstone;
   - search, public data and any deployed derivative no longer contain its content;
   - the withdrawal list contains its public ID;
   - the next edition build contains the tombstone and excludes its content;
   - the log durably records the authorized erasure with its target and scope, and contains no erased value.
   The test also checks that retention-required withdrawal evidence remains, while backup expiry, provider deletion, mailbox sync and off-server journal pruning are covered by the restore drill and operational checks rather than by a claim that every row disappears immediately.
2. A restore drill is run before launch and then yearly, on the real infrastructure, onto a temporary machine; production itself is not modified. Before launch it uses a test account and an unpublished test testimony; after launch, the journal's real entries ([environments and test data](environments-and-test-data.md#rehearsals-and-drills)). It simulates total server loss and includes restoring a snapshot taken before the erasures, recovering the current journal independently, reconciling its records and verifying that failure to load the journal prevents reopening (deletion philosophy, principle 9). The result is recorded in `docs/operations/`.

## Open questions

1. [ ] Verify Hetzner backup object lock before the first production backup ([ADR 0015](../decisions/0015-backups-and-transactional-email.md), item 7). Select and test the recovery log storage and write method, including the evidence and limits for assessing its currency and independent recovery. Record the outcome in this section.
