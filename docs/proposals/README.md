# Proposals and decision queue

Open decisions are distinct from concluded studies. [AGENTS.md](../../AGENTS.md) defines when to record a decision and where binding outcomes belong.

## Study under review

- [Stack RFP](stack-rfp.md)

## Concluded studies

- [Infrastructure comparison](infrastructure.md)
- [Legal bases, retention duty and minors](legal-bases-and-minors.md)
- [Reference shelf candidate catalog](reference-shelf.md)

## Decision queue

The following questions were identified in the [system design assessment](../../findings/SYSTEM_DESIGN_ASSESSMENT.md). They do not block isolated experiments with synthetic data or settle a specification change.

1. [ ] How is a new request to the same parent addressed after the only stored parent address has been deleted on confirmation or expiry? This blocks implementing the candidate-change branch of the parental flow as specified.
2. [ ] What authority does an independently durable recovery instruction have if the associated database action did not commit, and what protective changes may remain after an operation is reported as failed? This blocks finalizing the withdrawal and recovery protocol and may require clarifying ADR 0039.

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
