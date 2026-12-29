# 0042. Confirm parental authorization in parallel with moderation

Status: Accepted (2026-12-13)

## Context

[ADR 0013](0013-legal-bases-and-minors.md) D5 settled the scope of parental authorization for contributors under 16, but not the flow. It did not say whether the parent confirms before or after moderation, how long an unconfirmed request lasts or what then happens to the submission, who can resend a link, or how a parent's later withdrawal of authorization is verified once their email has been deleted.

[ADR 0024](0024-lift-hold-decision-and-parental-link-lifetime.md) gave parental links the 15-minute lifetime of sign-in links. That lifetime protects bearer credentials that open a session on an account. A parental link opens no session: it shows one revision and authorizes one act.

Under GDPR art. 7(3) whoever gave consent may withdraw it at any time, as easily as it was given, and for a contributor under 16 that is the holder of parental responsibility (art. 8). The parent's right does not depend on the child's agreement.

## Decision

1. Moderation and parental confirmation proceed in parallel for any submitted under-16 revision that lacks valid standing authorization for this testimony and purpose, whether it is a first submission or an edit. Send the request on submission. Whichever decision comes second makes the candidate eligible for installation, subject to the other publication rules. An approved candidate with an outstanding request leaves the review queue for a separate "Awaiting parent" tab.
2. Direct confirmation applies to one exact revision; a newer candidate cannot use confirmation of an earlier candidate that was never published. Once the directly confirmed revision is published, the authorization also covers later moderated revisions of the same testimony for the same purpose, unless withdrawn. If the new candidate still needs direct confirmation and the preceding request exists, use its address. If it was deleted, ask for the parent's address again; do not retain the old one solely to check that it matches.
3. A parental request and its link are valid for 30 days. The link is single-use, stored only as a hash, confirmed by an explicit POST, and invalidated by a resend or a newer candidate. The contributor can resend it from their account page, within 3 requests per parent address per day. This replaces ADR 0024 item 4. Sign-in links keep their 15 minutes.
4. If the current candidate is pending or approved and the request expires unconfirmed, delete the request and tell the contributor. For a never-published testimony also delete the submission and close the case with "parental confirmation not received". For an edit, keep the edit private and leave the testimony and its visibility unchanged. The contributor can submit again through the ordinary edit flow. A request for a returned candidate simply lapses; the return's own expiry applies.
5. A parent's withdrawal of authorization uses the ordinary deletion lifecycle. After confirmation commits, show the withdrawal link on the receipt page and attempt the receipt email without a durable retry copy of the address or raw link. Store only a token hash on the consent record. A parent who lost the link writes to the project: the custodian hides the testimony at once and asks the contributor through the account email. If the current approved revision was self-consented by a contributor since aged 16 or over, the withdrawal reaches only hosted editions that captured parental-path revisions, through a privacy revision.
6. This amends ADR 0013 D5 on these points; its scope of authorization is unchanged.
7. For parental authorization, do not request, collect or retain identity documents, and do not use a third-party identity verification service.
8. The address for parental confirmation must differ from the contributor's sign-in address, ignoring case and surrounding whitespace. If the addresses match, ask for another address the parent or guardian controls. Without one, the submission cannot be published through this flow. A different address does not prove parental authority; review whether the remaining assurance is proportionate before launch.
9. A submitted under-16 declaration conflicts with a self-consented live baseline. Move the testimony to `awaiting-edit` as part of accepting the edit, even if a standing authorization covers the new revision. This protects the earlier version's exposure without treating the declaration itself as proof that the earlier consent was invalid. Do not treat the hide as contributor-controlled hiding, a legal hold, withdrawal or an instruction to rewrite released editions. A moderator may restore the earlier version only after determining that it remains safe and authorized, or approve a replacement subject to its own consent and moderation requirements.

## Consequences

- Neither the parent nor the moderator waits for the other, at the cost of a new request when a directly confirmed candidate changes before publication and no standing authorization applies.
- A mistaken under-16 declaration temporarily removes a valid testimony from live access and new edition selection until review. In exchange, the system does not continue serving it on potentially invalid self-consent while the custodian checks.
- Asking for the address again when it is no longer available avoids retaining the parent's address for this infrequent case; the service cannot establish that the address matches the earlier one.
- A parent who reads their email late still has a working link. The residual risk is that someone else with access to that email within 30 days can read the unpublished text and submit the confirmation. The link proves access to the mailbox, not parental authority.
- A separate revocation record is unnecessary: the withdrawal request is the evidence.
- A false withdrawal claim costs little, since the contributor can submit again, while ignoring a true one would continue processing without valid consent.
