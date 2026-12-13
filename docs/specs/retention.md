# Retention schedule

This schedule follows [ADR 0013](../decisions/0013-legal-bases-and-minors.md), with its identification-data interpretation corrected by [ADR 0021](../decisions/0021-hosting-identification-data-retention.md).

Issue: #18

Basis: [data model](data-model.md#retention) (objects and lifecycle events); [deletion lifecycle](deletion-lifecycle.md); [threat model](threat-model.md); [legal research](../research/legal-landscape.md), sections 6, 10 and 12.

Rule: every category of personal data has a period and a mechanism that ends it. A category without both is a defect, like an unclassified field ([data model](data-model.md#field-classification)). Every period here appears in the privacy notice (#19).

## Minimum data collected

The service collects:

- the account email address;
- the content and optional metadata the contributor chooses to give;
- the consent evidence;
- short-lived operational data.

It does not collect, and does not log:

- names beyond an optional display name;
- phone numbers or postal addresses;
- identity documents;
- device fingerprints;
- analytics or tracking identifiers;
- raw IP addresses in any persistent store.

The reverse proxy and the application are configured to log no raw IP address. Anti-abuse uses keyed hashes with a salt rotated at least daily ([data model](data-model.md#general-rules); ADR 0021).

## Schedule

| # | Data | Kept for | Starts at | Ended by | Basis |
| --- | --- | --- | --- | --- | --- |
| 1 | Sign-in tokens (hashed) | 15 minutes valid; deleted within 24 hours | Creation | Scheduled job | Security (6(1)(f)) |
| 2 | Contributor sessions | 30 days of inactivity | Last use | Session expiry | Service (6(1)(b)) |
| 3 | Admin sessions | 12 hours | Sign-in | Session expiry | Security |
| 4 | Account email of an active account | While the account exists | | Account closure | Service, and the withdrawal channel |
| 5 | Account email after closure, with the account's creation and closure instants ([IdentificationRecord](data-model/IdentificationRecord.md) `account`) | 5 years in a restricted store, then deleted | End of user contract at closure | Scheduled job | Decree 2021-1362 art. 2 |
| 6 | Accounts with nothing submitted | Deleted after 12 months without sign-in, after a notice email 30 days before. Nothing is kept in the restricted store, pending the legal review ([ADR 0036](../decisions/0036-create-accounts-at-first-sign-in.md)). | Last sign-in | Scheduled job | Storage limitation |
| 8 | Submitted, unmoderated testimonies | Until a decision | Submission | Moderation | Consent |
| 9 | Submitted testimonies never published, whose latest revision was returned, and their revisions | 6 months without an edit | Return | Scheduled job, after a reminder email 30 days before | Giving the contributor time to edit, and handling disputes about the decision |
| 10 | Published testimony, identity, disclosure and structured fields | Until withdrawal or removal | Publication | Deletion lifecycle | Consent (6(1)(a), 9(2)(a)) |
| 11 | Revision bodies other than the public, archived, pending and latest returned revisions | Deleted as soon as a revision is none of these | Review or edit | Review and edit handling | Informed review, and genuine removal by the contributor ([Revision](data-model/Revision.md), rule 7) |
| 12 | Consent and age evidence | While the testimony is published, then a minimal record (public ID, consent dates, accepted legal-text version identifiers, without a revision reference or testimony text) for 5 years | Withdrawal | Scheduled job | Showing lawful processing; 5 years matches the general limitation period of French civil law (Code civil art. 2224) |
| 13 | Parental verification data ([ParentalRequest](data-model/ParentalRequest.md): parent email, link hash) | Until confirmation, at most 30 days after the latest link was sent, or until a newer candidate replaces it | Request | Deleted at confirmation, replacement or expiry | CNIL Recommendation 7 |
| 14 | Moderation records (ordinary) | 12 months after decision, but not while referenced by an active returned candidate or active hold, or while scheduled | Decision, or end of active dependency if later | Scheduled job | Accountability and guidance needed for a live correction |
| 15 | Moderation records and notices about illegal content | No routine retention after the case and any applicable review period end. The review period ends 7 days after the 30-day review window, or when a registered review request concludes, if later ([ADR 0038](../decisions/0038-defer-irreversible-moderation-effects.md));  selected evidence only for a specific legal duty or concrete claim | Case closure, or end of applicable review period if later | Delete at closure or review-period end; delete held evidence when the basis ends | [ADR 0022](../decisions/0022-restore-journal-and-closed-case-deletion.md) |
| 16 | Third-party notices (other) | 12 months | Outcome | Scheduled job | Accountability |
| 17 | Withdrawal requests in progress | Until completion | Request | Deletion lifecycle | |
| 18 | Withdrawal evidence (public ID, completion date, minor flag) | 5 years, then deleted. The public tombstone stays: it holds no personal data. | Completion | Scheduled job | Showing compliance |
| 19 | Rate-limit counters | The counting window, at most 24 hours | Window start | Expiry | Security |
| 20 | Application logs (no text, emails or raw IP addresses) | 14 days | Writing | Log rotation | Security, operations |
| 21 | Reverse-proxy access logs (no raw IP addresses) | 14 days | Writing | Log rotation | Security, operations |
| 22 | Error reports | 30 days | Writing | Rotation | Operations |
| 23 | Email provider logs | As short as the provider allows; target 30 days or less | Sending | Provider, per the DPA | Processor (#10) |
| 24 | Project mailbox: correspondence about a request | Until the request is complete | | Manual, part of the deletion procedure | |
| 25 | Project mailbox: other correspondence | Up to 12 months | Receipt | Manual, monthly review; delete at 11 months | |
| 26 | Backups | 30 days, equal to the object-lock period ([ADR 0015](../decisions/0015-backups-and-transactional-email.md)) | Backup | Lock expiry and rotation, plus erase-on-restore | Recovery ([deletion lifecycle](deletion-lifecycle.md#backups)) |
| 27 | Encrypted off-server erase-on-restore journal | Until no restorable backup can reintroduce the erased data | Erasure instruction recorded | Scheduled job | Deletion lifecycle |
| 28 | Hosted editions | As published; superseded revisions deleted when a privacy revision is published | | Privacy revision | Consent; archival model |
| 29 | Mirror-operator contacts | While they ask to be notified | Registration | On request | Legitimate interest |
| 30 | Previously published testimonies in `awaiting-edit` | Indefinitely while hidden for a required correction, until an edit is approved or the testimony is withdrawn ([Revision](data-model/Revision.md), rule 6) | Hidden for correction | Deletion lifecycle on withdrawal | Consent (6(1)(a)); the contributor can still edit or withdraw |
| 32 | Other collected account data covered by Article 3. None is collected in the first release ([ADR 0037](../decisions/0037-first-release-identification-records.md)). | 1 year in a restricted store | Contract end or account closure, as applicable | Scheduled job | Decree 2021-1362 art. 3 |
| 33 | Collected hosting connection data covered by Article 5: the account email and instant of each content operation by the contributor ([IdentificationRecord](data-model/IdentificationRecord.md) `create`, `edit`, `delete`) | 1 year in a restricted store | Each covered creation, edit or deletion | Scheduled job | Decree 2021-1362 arts. 5, 7 and 8 |
| 34 | Back-office case and action history | While open, then the period of the linked moderation, notice or privacy record; service cases 12 months after closure | Case closure | Scheduled job | Operational traceability without a permanent global log |
| 35 | Refused submissions, and submissions closed as unreviewable, with their revisions | Until the scheduled refusal falls due, 37 days after the decision, or until a registered review request concludes, if later | Refusal | Scheduled job | Allowing a review of the decision ([ADR 0038](../decisions/0038-defer-irreversible-moderation-effects.md)) |

Rows 7 and 31 are retired; unsubmitted drafts stay in the contributor's browser ([ADR 0035](../decisions/0035-browser-only-drafts.md)). Rows keep their numbers because other documents cite them.

## Scheduled jobs

One daily job applies the schedule entries whose ending mechanism is a scheduled job, and the [deferred moderation effects](data-model/ModerationRecord.md#deferred-effects) that have fallen due, skipping those whose target has an open review request. The same job sends the row 9 reminder to submissions whose 30-day warning day is that day, so no flag is stored; a missed run skips that courtesy reminder. There is no other scheduler; the job is a management command run by a systemd timer ([ADR 0010](../decisions/0010-stack-django-postgresql.md)). It reports to the custodian what it deleted, as counts, never as content. A job failure is an operational alert (#32). Log rotation and backup rotation are configured in the server and backup tool, and checked in the yearly drill ([deletion lifecycle](deletion-lifecycle.md#testing-and-drills)).

## Account closure

In the first release, closing an account withdraws its testimony before the account is closed. Keeping a published testimony after account closure is deferred ([roadmap](../roadmap.md#deferred-capabilities)). Closure writes the account's identification record and deletes the account row ([ADR 0037](../decisions/0037-first-release-identification-records.md)). The restricted identification-data store follows its statutory clocks and cannot be used for sign-in or publication.
