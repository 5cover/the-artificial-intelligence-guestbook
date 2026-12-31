# Retention schedule

This schedule follows [ADR 0013](../decisions/0013-legal-bases-and-minors.md), with its identification-data interpretation corrected by [ADR 0021](../decisions/0021-hosting-identification-data-retention.md).

Issue: #18

Basis: [data model](data-model.md#retention) (objects and lifecycle events); [deletion lifecycle](deletion-lifecycle.md); [threat model](threat-model.md); [legal research](../research/legal-landscape.md), sections 6, 10 and 12.

Rule: every category of personal data has a period and a mechanism that ends it. A category without both is a defect, like a field without an explained policy ([data model](data-model.md#field-policies)). Every period here appears in the privacy notice (#19). Shared duration names are defined in the [data model](data-model.md#named-durations); this schedule specifies their triggers and ending mechanisms, not just their lengths.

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

The reverse proxy and the application are configured to log no IP address in any form. Anti-abuse uses keyed hashes with a salt rotated at least daily, held in rate-limit state and never written to logs ([data model](data-model.md#general-rules); ADR 0021).

## Schedule

\#|Data|Kept for|Starts at|Ended by|Basis
-|-|-|-|-|-
1|Sign-in tokens (hashed)|`sign-in-validity` valid; deleted once used or expired, within `sign-in-cleanup-limit`|Creation|Scheduled job|Security (6(1)(f))
2|Contributor sessions|30 days of inactivity|Last use|Session expiry|Service (6(1)(b))
3|Admin sessions|12 hours|Sign-in|Session expiry|Security
4|Account email of an active, restricted or held account|While the account exists||Account closure|Service, and the withdrawal channel
5|Account email after closure, with the account's creation and closure instants ([IdentificationRecord](data-model/IdentificationRecord.md) `account`)|`closed-account-identification-retention` in a restricted store, then deleted|End of user contract at closure|Scheduled job|Decree 2021-1362 art. 2
6|Accounts with nothing submitted|Deleted after `inactive-account-grace` without sign-in, with a notice email `advance-notice` before. Nothing is kept in the restricted store, pending the legal review ([ADR 0036](../decisions/0036-create-accounts-at-first-sign-in.md)).|Last sign-in|Scheduled job|Storage limitation
8|Submitted, unmoderated testimonies|Until a decision, and at most `routine-case-retention` after submission, when the submission expires ([Testimony](data-model/Testimony.md#state-transitions))|Submission|Moderation, or the scheduled expiry|Consent
9|Submitted testimonies never published, whose latest revision was returned, and their revisions|`returned-submission-grace` without an edit|Return|Scheduled job, after a reminder email `advance-notice` before|Giving the contributor time to edit, and handling disputes about the decision
10|Published testimony, identity, disclosure and structured fields|Until withdrawal or removal|Publication|Deletion lifecycle|Consent (6(1)(a), 9(2)(a))
11|Revision bodies other than the retained approved baseline and current candidate|Deleted as soon as a revision is neither of these, subject to a legal hold|Review or edit|Review and edit handling|Informed review, and genuine removal by the contributor ([revision body retention](data-model/Revision.md#body-retention-and-access))
12|Consent and age evidence|While the testimony is published, then a minimal record (public ID, consent dates, accepted legal-text version identifiers, without a revision reference or testimony text) for `compliance-evidence-retention`|Withdrawal|Scheduled job|Showing lawful processing; 5 years matches the general limitation period of French civil law (Code civil art. 2224)
13|Parental verification data ([ParentalRequest](data-model/ParentalRequest.md): parent email, link hash)|Until confirmation, at most `parental-confirmation-validity` after the latest link was sent, or until a newer candidate replaces it|Request|Deleted at confirmation, replacement or expiry|CNIL Recommendation 7
14|Moderation records (ordinary)|`routine-case-retention` after decision, but not while referenced by an active returned candidate or active hold, or while scheduled|Decision, or end of active dependency if later|Scheduled job|Accountability and guidance needed for a live correction
15|Moderation records and notices about illegal content|No routine retention after the case and any applicable review period end. The review period ends 7 days after the 30-day review window, or when a registered review request concludes, if later ([ADR 0038](../decisions/0038-defer-irreversible-moderation-effects.md));  selected evidence only for a specific legal duty or concrete claim|Case closure, or end of applicable review period if later|Delete at closure or review-period end; delete held evidence when the basis ends|[ADR 0022](../decisions/0022-restore-journal-and-closed-case-deletion.md)
16|Third-party notices (other)|`routine-case-retention`|Outcome|Scheduled job|Accountability
17|Withdrawal requests in progress|Until completion|Request|Deletion lifecycle
18|Withdrawal evidence (public ID, completion date)|`compliance-evidence-retention`, then deleted. The public tombstone stays: it holds no personal data.|Completion|Scheduled job|Showing compliance
19|Rate-limit counters|The counting window, at most `rate-limit-max-window`|Window start|Expiry|Security
20|Application logs, including unhandled error reports (no text, emails, tokens or IP addresses)|14 days|Writing|Log rotation|Security, operations
21|Reverse-proxy access logs (no IP addresses, no query strings)|14 days|Writing|Log rotation|Security, operations
23|Email provider logs|As the provider's DPA sets; checked at the pre-launch review and on any provider change|Sending|Provider, per the DPA|Processor (#10)
24|Project mailbox: correspondence about a request|Until the request is complete||Manual, part of the deletion procedure
25|Project mailbox: other correspondence|Up to `correspondence-retention-limit`|Receipt|Manual, monthly review; delete at 11 months
26|Backups|`backup-retention`, equal to the object-lock period ([ADR 0015](../decisions/0015-backups-and-transactional-email.md))|Backup|Lock expiry and rotation, plus erase-on-restore|Recovery ([deletion lifecycle](deletion-lifecycle.md#backups))
27|Encrypted off-server erase-on-restore journal|Erasure metadata until no restorable backup can reintroduce the erased data; public-ID high-water mark and per-testimony public revision floors retained|Erasure or allocation recorded in the journal|Prune after the applicable backup expiry; retain allocation floors|Deletion lifecycle
28|Hosted editions|As published; superseded revisions deleted when a privacy revision is published||Privacy revision|Consent; archival model
29|Mirror-operator contacts|While they ask to be notified|Registration|On request|Legitimate interest
30|Previously published testimonies in `awaiting-edit`|While hidden for a required correction, until an edit is approved or the testimony is withdrawn, and at most `routine-case-retention` after the hide. Then the custodian restores the retained safe approved baseline or withdraws the testimony with notice ([Revision](data-model/Revision.md), rules 4 and 6)|Hidden for correction|Deletion lifecycle on withdrawal, or the custodian's decision at expiry|Consent (6(1)(a)); the contributor can still edit or withdraw
32|Other collected account data covered by Article 3. None is collected in the first release ([ADR 0037](../decisions/0037-first-release-identification-records.md)).|`other-account-identification-retention` in a restricted store|Contract end or account closure, as applicable|Scheduled job|Decree 2021-1362 art. 3
33|Collected hosting connection data covered by Article 5: the account email and instant of each content operation by the contributor ([IdentificationRecord](data-model/IdentificationRecord.md) `create`, `edit`, `delete`)|`content-operation-identification-retention` in a restricted store|Each covered creation, edit or deletion|Scheduled job|Decree 2021-1362 arts. 5, 7 and 8
34|Back-office case and action history|While open, then the period of the linked moderation, notice or privacy record; service cases `routine-case-retention` after closure|Case closure|Scheduled job|Operational traceability without a permanent global log
35|Refused submissions, and submissions closed as unreviewable, with their revisions|Ordinary refused submissions are erased promptly; unreviewable submissions are kept until the scheduled effect falls due, 37 days after the decision, or until a registered review request concludes, if later. A legal hold or preservation duty can delay erasure|Refusal or unreviewable decision|Refusal operation; scheduled job for unreviewable closure|Reconsideration and retention rules ([ADR 0038](../decisions/0038-defer-irreversible-moderation-effects.md))
36|Outbox messages|Until sent, withheld or permanently failed, then `routine-case-retention` after queueing ([OutboxMessage](data-model/OutboxMessage.md), rule 8)|Queueing|Application notice attempt, then scheduled job|Service notices, and accountability for them

Rows 7 and 31 are retired; unsubmitted drafts stay in the contributor's browser ([ADR 0035](../decisions/0035-browser-only-drafts.md)). Rows keep their numbers because other documents cite them.

## Scheduled jobs

One daily job applies the schedule entries whose ending mechanism is a scheduled job, and the [deferred moderation effects](data-model/ModerationRecord.md#deferred-effects) that have fallen due, skipping those whose target has an open review request. The same job sends the row 9 reminder to submissions whose warning day is that day, so no flag is stored; a missed run skips that courtesy reminder. The daily job runs as a management command. Notice attempts happen immediately after commit, without a separate sender ([OutboxMessage](data-model/OutboxMessage.md), rule 2). The health job also runs on a timer ([health checks](back-office.md#health-checks)). There is no other scheduler ([ADR 0010](../decisions/0010-stack-django-postgresql.md)). It reports to the custodian what it deleted, as counts, never as content. A job failure is an operational alert (#32). Log rotation and backup rotation are configured in the server and backup tool, and checked in the yearly drill ([deletion lifecycle](deletion-lifecycle.md#testing-and-drills)).

## Account closure

Account closure follows the [deletion lifecycle](deletion-lifecycle.md#testimony-withdrawal-procedure). Keeping a published testimony after account closure is deferred ([roadmap](../roadmap.md#deferred-capabilities)). The restricted identification-data store follows its statutory clocks and cannot be used for sign-in or publication.
