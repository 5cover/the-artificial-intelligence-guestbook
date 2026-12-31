# Proposals and decision queue

Open decisions are distinct from concluded studies. [AGENTS.md](../../AGENTS.md) defines when to record a decision and where binding outcomes belong.

## Study under review

- [Stack RFP](stack-rfp.md)

## Concluded studies

- [Infrastructure comparison](infrastructure.md)
- [Legal bases, retention duty and minors](legal-bases-and-minors.md)
- [Reference shelf candidate catalog](reference-shelf.md)

## Decision queue

- [Moderation review and disposal](../../findings/APPEAL_SIMPLIFICATION_ASSESSMENT.md): the [pre-launch legal review](../procedures/pre-launch-privacy-and-security-review.md#questions-to-answer) assesses the narrower route for ordinary never-published refusals and records the owner's choice. It does not block unrelated implementation; the current rules remain binding until changed.

- [Identification-data access and recovery](../research/legal-landscape.md#follow-up-2026-12-29-access-storage-and-recovery): the privacy review must reconcile the conflicting access rules before this part of the export is implemented and assess the loss window before launch.

- [Backup provider object lock and listings](../specs/deletion-lifecycle.md#open-questions): blocks relying on the journal and the first production backup (open question 1).

Recovery protocol implementation and its failure drills remain implementation work, not an accepted claim that the protocol has been proven.

Legal-text drafting (#19) and the pre-launch review (#34) are unfinished deliverables, not an unresolved choice of reviewer. See the [legal draft inventory](../README.md#legal-drafts) and [ADR 0007](../decisions/0007-privacy-review-path.md).

## Deferred decisions

No current work is blocked by these choices. Reopen each when its trigger occurs, which may be before or after launch.

Decision|Trigger|Where
-|-|-
Third edition-copy site, including whether an institutional deposit supplies it|Before the annual procedure places three edition copies|[Archive format](../specs/archive-format.md#copies-and-fixity); [institutional custodians](../research/institutional-custodians.md)
Whether documentation and schemas are deposited on Zenodo|Same as above|[Institutional custodians](../research/institutional-custodians.md)
Who reviews moderation appeals|A second moderator joins|[Publishing rules](../legal/publishing-rules.md), "Asking for a review"
A standby transactional mail provider|Sign-in outages become a problem|[ADR 0015](../decisions/0015-backups-and-transactional-email.md), item 6
WAL archiving, for a recovery point finer than a day|Daily loss becomes unacceptable|[ADR 0015](../decisions/0015-backups-and-transactional-email.md), item 5
Moving the server away from OVHcloud|An account problem, or the project goes public at scale|[ADR 0014](../decisions/0014-provisional-vps-ovhcloud.md)
A region filter|Enough testimonies give a region|[Browsing and filters](../specs/browsing-and-filters.md#filters-offered)
Publishing the edition signing key on keys.openpgp.org and in a Web Key Directory for `contact@theaiguestbook.org`, or neither|Preparing the first real edition (2027.0)|[Identifiers](../specs/identifiers.md#edition-signing-key)
Registry lock for the domain|Registrar risk increases or the ordinary lock proves insufficient|[Domain record](../operations/domain.md), "Pending"
Detached testimony after account closure|Contributor need justifies a verified withdrawal path without an active account|[Delivery roadmap](../roadmap.md#deferred-capabilities)
