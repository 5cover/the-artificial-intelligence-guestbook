# Proposals and decision queue

Open decisions are distinct from concluded studies. [AGENTS.md](../../AGENTS.md) defines when to record a decision and where binding outcomes belong.

## Concluded studies

- [Stack RFP](stack-rfp.md)
- [Infrastructure comparison](infrastructure.md)
- [Legal bases, retention duty and minors](legal-bases-and-minors.md)
- [Reference shelf candidate catalog](reference-shelf.md)

## Decision queue

- **Publication consent control and wording.** Decide whether one clearly labelled final confirmation can replace the checkbox while meeting the explicit consent requirement in [ADR 0013](../decisions/0013-legal-bases-and-minors.md#decision). Blocks finalizing the submission consent UI and copy in both languages.
- **Parental authorization when the account and parent share an email address.** Decide how to handle shared mailboxes without treating mailbox access alone as parental authority, collecting identity documents or using a verification service ([ADR 0042](../decisions/0042-parallel-parental-confirmation.md)). Blocks finalizing the under-16 confirmation flow.

Legal-text drafting (#19) and the pre-launch review (#34) are unfinished deliverables, not an unresolved choice of reviewer. See the [legal draft inventory](../README.md#legal-drafts) and [ADR 0007](../decisions/0007-privacy-review-path.md).

## Deferred decisions

No current work is blocked by these choices. Reopen each when its trigger occurs, which may be before or after launch.

| Decision | Trigger | Where |
| --- | --- | --- |
| Institution for deposit of editions, as a fourth copy and second custody | There are testimonies to deposit | [Archive format](../specs/archive-format.md#copies-and-fixity); [institutional custodians](../research/institutional-custodians.md) |
| Whether documentation and schemas are deposited on Zenodo | Same as above | [Institutional custodians](../research/institutional-custodians.md) |
| Who reviews moderation appeals | A second moderator joins | [Publishing rules](../legal/publishing-rules.md), "Asking for a review" |
| A standby transactional mail provider | Sign-in outages become a problem | [ADR 0015](../decisions/0015-backups-and-transactional-email.md), item 6 |
| WAL archiving, for a recovery point finer than a day | Daily loss becomes unacceptable | [ADR 0015](../decisions/0015-backups-and-transactional-email.md), item 5 |
| Moving the server away from OVHcloud | An account problem, or the project goes public at scale | [ADR 0014](../decisions/0014-provisional-vps-ovhcloud.md) |
| A region filter | Enough testimonies give a region | [Browsing and filters](../specs/browsing-and-filters.md#filters-offered) |
| Publishing the edition signing key on keys.openpgp.org and in a Web Key Directory for `contact@theaiguestbook.org`, or neither | Preparing the first real edition (2027.0) | [Identifiers](../specs/identifiers.md#edition-signing-key) |
| Registry lock for the domain | Registrar risk increases or the ordinary lock proves insufficient | [Domain record](../operations/domain.md), "Pending" |
| Detached testimony after account closure | Contributor need justifies a verified withdrawal path without an active account | [Delivery roadmap](../roadmap.md#deferred-capabilities) |
