# 0042. Confirm parental authorization in parallel with moderation

Status: Accepted (2026-12-13)

## Context

[ADR 0013](0013-legal-bases-and-minors.md) D5 settled the scope of parental authorization for contributors under 16, but not the flow. It did not say whether the parent confirms before or after moderation, how long an unconfirmed request lasts or what then happens to the submission, who can resend a link, or how a parent's later withdrawal of authorization is verified once their email has been deleted.

[ADR 0024](0024-lift-hold-decision-and-parental-link-lifetime.md) gave parental links the 15-minute lifetime of sign-in links. That lifetime protects bearer credentials that open a session on an account. A parental link opens no session: it shows one revision and authorizes one act.

Under GDPR art. 7(3) whoever gave consent may withdraw it at any time, as easily as it was given, and for a contributor under 16 that is the holder of parental responsibility (art. 8). The parent's right does not depend on the child's agreement.

## Decision

1. Moderation and parental confirmation proceed in parallel, and first publication requires both. The parental request is sent when the contributor submits. Whichever of approval and confirmation completes second publishes. An approved first candidate waiting for its parent leaves the review queue for a separate "Awaiting parent" tab that shows its confirmation status.
2. A confirmation applies to one exact revision. A newer candidate, whether an edit by the contributor or a correction after a return, needs a new request. If the preceding request still exists, send the new request to its address. If it has been deleted, ask the contributor to enter the parent's address again; do not retain the old address solely to check that it matches. The newly supplied address need not be the same as the earlier one.
3. A parental request and its link are valid for 30 days. The link is single-use, stored only as a hash, confirmed by an explicit POST, and invalidated by a resend or a newer candidate. The contributor can resend it from their account page, within 3 requests per parent address per day. This replaces ADR 0024 item 4. Sign-in links keep their 15 minutes.
4. If the current candidate is pending or approved and is not confirmed within 30 days of its latest request, the system deletes the submission and the parent's email and tells the contributor. The back-office case closes with the outcome "parental confirmation not received". There is no special resubmission flow: the contributor can submit again. A request for a returned candidate simply lapses; the return's own expiry applies.
5. A parent's withdrawal of authorization is a withdrawal of the testimony through the ordinary deletion lifecycle. The parent's confirmation receipt contains a withdrawal link, stored only as a token hash on the consent record, so possession of the link is the verification and no data about the parent is kept. A parent who lost it writes to the project: the custodian hides the testimony at once and asks the contributor through the account email. If the current approved revision was self-consented by a contributor since aged 16 or over, the withdrawal reaches only hosted editions that captured parental-path revisions, through a privacy revision.
6. This amends ADR 0013 D5 on these points; its scope of authorization is unchanged.
7. For parental authorization, do not request, collect or retain identity documents, and do not use a third-party identity verification service.
8. The address for parental confirmation must differ from the contributor's sign-in address, ignoring case and surrounding whitespace. If the addresses match, ask for another address the parent or guardian controls. Without one, the submission cannot be published through this flow. A different address does not prove parental authority; review whether the remaining assurance is proportionate before launch.

## Consequences

- Neither the parent nor the moderator waits for the other, at the cost of a second request when a confirmed candidate changes before publication.
- Asking for the address again when it is no longer available avoids retaining the parent's address for this infrequent case; the service cannot establish that the address matches the earlier one.
- A parent who reads their email late still has a working link. The residual risk is that someone else with access to that email within 30 days can read the unpublished text and submit the confirmation. The link proves access to the mailbox, not parental authority.
- A separate revocation record is unnecessary: the withdrawal request is the evidence.
- A false withdrawal claim costs little, since the contributor can submit again, while ignoring a true one would continue processing without valid consent.
