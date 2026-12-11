# Withdrawal and deletion lifecycle

Issue: #16

Basis: [deletion philosophy](../constitution/deletion-philosophy.md); [archival model](../constitution/archival-model.md); plan sections 20 to 22; [data model](data-model.md); [identifiers](identifiers.md#http-semantics-by-testimony-state); [threat model](threat-model.md); [legal research](../research/legal-landscape.md), sections 4, 6, 10 and 12.

The goal is that deletion is a procedure, not an investigation (deletion philosophy, principle 3). This document lists every place personal data can live, what removes it from each, and how long that takes.

## Requests

| Request | Who | Scope |
| --- | --- | --- |
| Withdraw a testimony | The contributor | The testimony, its versions, identity, disclosure, structured fields, translations and consent record |
| Withdraw one identity field | The contributor | One public-identity field (for example the display name). Produces a new public version and a privacy revision of editions containing the old value. |
| Remove superseded text from editions | The contributor | Text that an edit removed but that hosted editions still contain ([Revision](data-model/Revision.md), rule 8). Produces a privacy revision of those editions with the current text. |
| Close the account | The contributor | The account's testimony (withdrawn as above), then the account |
| Removal after a notice or a later finding | The moderator | As a testimony withdrawal; the cause is recorded privately ([ModerationRecord](data-model/ModerationRecord.md)) |
| Erasure of data collected from a minor | The contributor, as a minor or later as an adult | As a testimony withdrawal, handled "dans les meilleurs délais" (Loi I&L art. 51 II, [legal research on minors](../research/legal-landscape.md#minors-gdpr-art-8-loi-il-arts-45-and-51)). No adult's approval is needed. |
| Other data-subject rights | Anyone | Access, rectification and objection follow the request procedure in `docs/legal/` (#19) |

Verification of authorship, in this order:

1. With an account: a magic link sent to the account email.
2. Without an account, after closure (retention schedule, [Withdrawal list and mirrors](#withdrawal-list-and-mirrors)):
   1. the withdrawal code: at closure, the contributor receives a random code, shown once and sent by email. Only a keyed hash of it is stored with the testimony. Presenting the code proves authorship, whoever holds it, so the contributor is told to keep it like a password;
   2. control of the original mailbox: the requester gives the address they used, and the service sends a magic link to it only if its keyed HMAC matches the one stored with the testimony at closure. Knowing the address is not enough; clicking the link proves control of it.
3. Neither is available: the request cannot be verified, because the testimony holds no other information that only its author could know. The contributor is told so in writing within one month, with the reason, the kind of information that would allow verification, and their right to complain to the CNIL and to seek a judicial remedy (GDPR art. 12(4)). GDPR allows the refusal when the controller demonstrates that it cannot identify the data subject, and does not require it to collect more data for that purpose (art. 11(2) and 12(2); EDPB Guidelines 01/2022 on the right of access, checked through search summaries on 2026-11-19). The custodian does not judge whether a request "sounds genuine", and never asks for identity documents ([legal research on minors](../research/legal-landscape.md#minors-gdpr-art-8-loi-il-arts-45-and-51), on CNIL Recommendation 7). The warning at closure says this plainly.

Facts that are public, or that an impostor could reconstruct, such as the text, the display name or the publication date, never count as proof. The exact submission time is not used either: contributors do not remember it, and it would only reward whoever guesses.

Deadline: without undue delay and within one month of receipt (GDPR art. 12(3), to be confirmed in the request procedure). Target for the automated steps of [Testimony withdrawal procedure](#testimony-withdrawal-procedure): immediate.

1. A request record is opened on receipt, with its deadline. The contributor receives a written answer within the deadline even when the deletion is automatic, and any extension is recorded with its reason. Automatic deletion does not replace the answer: the CNIL's 2026 sanction against Extia concerned late replies and undocumented retention ([privacy research](../research/privacy-failures.md), R16.1).
2. A person who contributed as a minor can withdraw alone. Their withdrawal prevails over a parent's earlier consent, and no adult's approval is asked ([privacy research](../research/privacy-failures.md), R17.5).
3. Identity documents are never requested by default. Any that arrive anyway, in the mailbox or elsewhere, are deleted under the same request record (R16.7).

## Inventory of places

| # | Place | What it may hold | Under project control | Removed by | Delay |
| --- | --- | --- | --- | --- | --- |
| 1 | PostgreSQL rows | Everything in the data model | Yes | Deletion job ([Testimony withdrawal procedure](#testimony-withdrawal-procedure), step 2) | Immediate |
| 2 | PostgreSQL storage remnants | Dead row versions and WAL segments still on disk | Yes | Autovacuum and WAL recycling; the deletion job runs `VACUUM` on affected tables | Hours to days. Requirement for #26: the database volume is encrypted at rest, so that remnants are not readable from a detached disk. |
| 3 | Search vectors | Derived text | Yes | Derived in the database, so deleted with the row | Immediate |
| 4 | Reverse-proxy page cache | Rendered HTML of the testimony page and listings | Yes | Purge by URL in the deletion job; short cache lifetimes as a backstop | Immediate, at most the cache lifetime |
| 5 | Static renderings | Pre-rendered testimony pages and listings (ADR 0006), and the static data files and Markdown views ([identifiers](identifiers.md#data-urls)) | Yes | Regenerated without the testimony; the testimony page becomes the tombstone | Immediate |
| 6 | Hosted editions | Edition packages served for download | Yes | Privacy revision ([Privacy revisions of editions](#privacy-revisions-of-editions)) | Within 30 days of verification |
| 7 | Withdrawal list | Public IDs of withdrawn testimonies | Yes | Not removed: it is the mechanism ([Withdrawal list and mirrors](#withdrawal-list-and-mirrors)) | Updated immediately |
| 8 | Backups | Database dumps and file backups, encrypted | Yes | Expiry by rotation, plus erase-on-restore ([Backups](#backups)) | At most 30 days (ADR 0015) |
| 9 | Application and proxy logs | URLs with the public ID, timestamps, hashed or no IP addresses; never text or emails | Yes | Log rotation | Retention schedule (#18) |
| 10 | Email provider | The account email and message metadata for sign-in and notification emails | Under contract (processor) | The provider's retention, set in the DPA | Per provider (#10) |
| 11 | Project mailbox | Correspondence with the contributor about the request | Yes | Deleted when the request is complete, except the minimal evidence record | Upon completion |
| 12 | Custodian's own devices | The mail client's synced copy of the project mailbox (IMAP); otherwise nothing by policy, with no local exports or copies of unpublished content | Yes | Deletion on the server over IMAP, which the client mirrors; the disk is encrypted ([mailbox procedure](../procedures/project-mailbox-and-dmarc.md#rules-for-the-custodians-computer)) | At the next sync |
| 13 | Search engines | Cached copies and snippets | No | The 410 response, plus removal requests through the engines' own tools | Days to weeks, not guaranteed |
| 14 | Web archives (Internet Archive, BnF dépôt légal) | Captures of published pages | No | Exclusion request where the archive offers one. The BnF's handling of erasure is unverified ([domain research](../research/domain-and-persistence.md)). | Not guaranteed |
| 15 | Third-party mirrors and downloads of editions | Full editions | No | The withdrawal list, and notification of known mirrors ([Withdrawal list and mirrors](#withdrawal-list-and-mirrors)) | Not guaranteed |
| 16 | Off-server erase-on-restore journal | Stable target identifiers and replay metadata | Yes | Pruning after affected backups expire ([Backups](#backups)) | Until no restorable backup can undo the erasure |

Places 13 to 15 are outside the project's control. Contributors are told so before they submit (deletion philosophy, principle 6), using the wording drafted in the [legal research on withdrawal and archival editions](../research/legal-landscape.md#right-to-erasure-withdrawal-and-archival-editions).

## Testimony withdrawal procedure

After persisting the replay instruction ([Backups](#backups)), the deletion job runs these steps in order, in one transaction where the steps touch the database, and records each step in the withdrawal request ([WithdrawalRequest](data-model/WithdrawalRequest.md)).

1. Set the testimony to `withdrawn` and create the tombstone. From this moment the URL answers 410 with the tombstone, and no listing, search or feed includes the testimony.
2. Delete the text versions, public identity, authorship disclosure, structured fields, translations and consent record. Clear the testimony row's fields according to the Withdrawn column in [Testimony](data-model/Testimony.md). Delete moderation records and notices about the testimony, subject to the case-closure and preservation rules in the [retention schedule](retention.md), row 15.
3. Run `VACUUM` on the affected tables.
4. Purge the reverse-proxy cache for the testimony URL in every locale, and for the listing and search pages.
5. Regenerate the static renderings affected.
6. Add the public ID to the withdrawal list, with the editions that contain it.
7. Schedule the privacy revision of every hosted edition containing the testimony ([Privacy revisions of editions](#privacy-revisions-of-editions)).
8. Verify that the erase-on-restore instruction recorded before the erasure is durable ([Backups](#backups)).
9. File removal requests with major search engines for the URL if it was indexed, and with the Internet Archive if it holds captures. These are manual steps for the custodian, listed in the job's output.
10. Notify known mirror operators ([Withdrawal list and mirrors](#withdrawal-list-and-mirrors)).
11. Confirm completion to the contributor, including what could not be guaranteed (places 13 to 15). Then delete the correspondence (place 11).
12. Keep the evidence record: `public_id`, `completed_at` and `minor_at_collection`, with no account link ([WithdrawalRequest](data-model/WithdrawalRequest.md)).

Field-level withdrawal follows steps 4 to 8, 10 and 11, with a new public version in place of steps 1 and 2. Persist replay instructions for field-level withdrawal, superseded-text removal and account closure under [Backups](#backups).

Account closure withdraws the testimony unless the contributor chooses to keep it detached ([retention schedule](retention.md#closing-an-account-while-keeping-the-testimony)). Preserve the legally required identification data in the restricted store before deleting the active account. The account email expires five years after closure; the other covered categories follow their own clocks ([ADR 0021](../decisions/0021-hosting-identification-data-retention.md)). The closure and erasure confirmations explain what was deleted, what was retained, and why. The restricted data must not be used for sign-in, moderation or withdrawal verification.

## Privacy revisions of editions

1. A privacy revision of edition `Y.n` is edition `Y.(n+1)`: the same content minus the withdrawn testimonies, with tombstones in their place and a changelog entry stating the number of withdrawals, not their identities ([archival model](../constitution/archival-model.md), principle 7).
   - For a [secret purge](../procedures/moderate-testimonies.md#a-testimony-contains-a-secret), disable affected downloads immediately. Use a safe, approved contributor revision in the replacement where available; otherwise omit the testimony from that edition until a safe replacement can be included. Do not publish a withdrawal tombstone or withdrawal-list entry unless the testimony was actually withdrawn.
2. Privacy revisions are batched, at most one a month, and within 30 days of the oldest verified request they include. Batching keeps the custodial burden bounded and avoids publishing a revision that pinpoints a single withdrawal date.
3. The superseded package is deleted from project hosting when the revision is published. Its checksums stay listed, so mirrors can recognize which version they hold.
4. Packaging details (BagIt and privacy-revision packaging) belong to the archive format (#13).

## Withdrawal list and mirrors

1. The project publishes a machine-readable withdrawal list at a permanent URL, with one entry per withdrawn testimony: `public_id` and the edition IDs that contained it. It contains nothing else ([WithdrawalRequest](data-model/WithdrawalRequest.md)).
2. The format is defined in the archive format (#13). It is also included in every edition, so that a mirror can apply it offline.
3. Mirror operators may register a contact address with the project to be notified. The registry of mirrors is private operational data.
4. The archive documentation and each edition's README ask mirror operators to apply the withdrawal list. The project does not claim it can enforce this (archival model, principle 9).

## Backups

1. Backups rotate (ADR 0015) so that no backup older than 30 days is kept. A withdrawn testimony disappears from all backups at most 30 days after withdrawal. The window equals the 30-day compliance-mode object lock proposed in the [infrastructure proposal](../proposals/infrastructure.md#retention-and-deletion-window). Each daily backup is immutable for 30 days, even against a compromised server, and expires when its lock ends. The window is published in the privacy notice. The tradeoff is recovery depth (60 or 90 days would allow later detection of corruption) against how long withdrawn data persists.
2. Erase-on-restore: keep the current encrypted journal with the backup provider, separate from snapshots ([ADR 0022](../decisions/0022-restore-journal-and-closed-case-deletion.md)). Store only stable target identifiers, operation, scope and replay metadata such as the effective time or revision boundary; never store erased values. Cover full testimony withdrawals, identity-field withdrawals, removal of superseded text from hosted editions, account closure (including closure that leaves a testimony published), deletion of closed illegal-content files, and purges of secret-bearing revisions.
   1. Persist a replayable instruction before committing an erasure that would otherwise lose the information needed to recover it. Record success only after the durable instruction and erasure are in place; failed or interrupted work must be safe to retry.
   2. Restore in isolation. Load and verify the current journal independently of the restored snapshot and replay it before reopening access, including to hosted artifacts. Replay is idempotent and must not undo later lawful edits or relink detached testimonies. If a required correction cannot be rebuilt without erased content, keep the affected artifact unavailable. If the journal is missing, unverified or fails to replay, keep the restored service offline.
   3. Prune only once no remaining restorable backup can reintroduce the erased data. Keep the journal keys and recovery access available without the original server.
3. Backups are encrypted client-side ([threat model](threat-model.md#backups-and-editions)). Their keys are part of the succession arrangements (#33).
4. Before reopening after a restore, verify that closed accounts are not reactivated and that required identification records remain available in the restricted store until their original deadlines. Delete expired records recovered from backup without resetting their clocks.

## Testing and drills

1. Automated tests withdraw a published fixture testimony and assert the applicable outcomes for the application-controlled places:
   - the testimony content, identity, disclosure, structured fields, translations and consent record are gone from the database;
   - its URL answers 410 with the content-free tombstone;
   - search, caches and static renderings no longer contain its content;
   - the withdrawal list contains its public ID;
   - the next edition build contains the tombstone and excludes its content;
   - the erase-on-restore journal contains a durable replay instruction without erased values.
   The test also checks that retention-required withdrawal evidence remains, while backup expiry, provider deletion, mailbox sync and off-server journal pruning are covered by the restore drill and operational checks rather than by a claim that every row disappears immediately.
2. A restore drill is run before launch and then yearly, on the real infrastructure, onto a temporary machine; production itself is not modified. Before launch it uses a test account and an unpublished test testimony; after launch, the journal's real entries ([environments and test data](environments-and-test-data.md#rehearsals-and-drills)). It simulates total server loss and includes restoring a snapshot taken before the erasures, recovering the current journal independently, replaying each supported operation and verifying that failure to load the journal prevents reopening (deletion philosophy, principle 9). The result is recorded in `docs/operations/`.
