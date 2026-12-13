# Proposals and decision queue

Open decisions are distinct from concluded studies. [AGENTS.md](../../AGENTS.md) defines when to record a decision and where binding outcomes belong.

## Concluded studies

- [Stack RFP](stack-rfp.md)
- [Infrastructure comparison](infrastructure.md)
- [Legal bases, retention duty and minors](legal-bases-and-minors.md)
- [Reference shelf candidate catalog](reference-shelf.md)

## Decision queue

| Decision | Why it is open | Blocks |
| --- | --- | --- |
| Whether the first edition needs `index.csv`, `paths.csv` and `withdrawals.csv` in addition to JSON | The CSV files duplicate JSON, and `paths.csv` has no truthful path or withdrawal value for a temporarily hidden testimony. Removing them reduces build and privacy-revision work. | Freezing the first-edition package and builder contract |
| Which age and consent path governs a correction after a contributor crosses the age-16 threshold | The specification records consent per submitted revision but does not say whether a later 16-or-over revision stays on the earlier parental path. | The correction form, parental confirmation, and publication checks |

These are choices reopened by the final specification audit. The recommended answers are to omit the duplicate CSV exports from the first edition and apply the age band declared for each newly submitted revision, with the approved revision's consent path governing its public fields. Deferred decisions are listed separately below.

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
| Registry lock for the domain | Registrar risk increases or the ordinary lock proves insufficient | [Domain record](../operations/domain.md), "Pending" |
| Detached testimony after account closure | Contributor need justifies a verified withdrawal path without an active account | [Delivery roadmap](../roadmap.md#deferred-capabilities) |
