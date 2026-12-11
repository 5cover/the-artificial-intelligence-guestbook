# Proposals and decision queue

Open decisions are distinct from concluded studies. [AGENTS.md](../../AGENTS.md) defines when to record a decision and where binding outcomes belong.

## Concluded studies

- [Stack RFP](stack-rfp.md)
- [Infrastructure comparison](infrastructure.md)
- [Legal bases, retention duty and minors](legal-bases-and-minors.md)
- [Reference shelf candidate catalog](reference-shelf.md)

## Decision queue

Decisions waiting for the owner are grouped by the work they unblock. Decisions that block nothing before launch are listed separately, with a trigger for reopening them.

The specification audit reopened one constitutional policy choice:

| Decision | Options and consequence | Blocks | References |
| --- | --- | --- | --- |
| May visitors combine public-field filters freely? | Keep the constitution's prohibition on granular combinations and constrain the browsing specification, or amend privacy assumption 7 to permit combinations while retaining publication-time privacy minimization. The current constitution and specification cannot both govern unchanged. | Final browsing/filter contract and the constitutional consistency review | [Privacy assumptions](../constitution/privacy-assumptions.md#principles), item 7; [editorial principles](../constitution/editorial-principles.md#presentation), item 2; [browsing and filters](../specs/browsing-and-filters.md#filters-offered) |
| What moderation-backlog target should be published? | Set a service target such as the former 14-day proposal, or operate without a public numeric target and monitor trend and oldest pending submission. | The recurring live-service check and any contributor-facing timeliness promise | [Check the live service](../procedures/check-live-service.md#weekly); [publishing rules](../legal/publishing-rules.md#asking-for-a-review) |

No other product or architecture decisions are currently queued. Add further audit-reopened choices here with what they block.

Legal-text drafting (#19) and the pre-launch review (#34) are unfinished deliverables, not an unresolved choice of reviewer. See the [legal draft inventory](../README.md#legal-drafts) and [ADR 0007](../decisions/0007-privacy-review-path.md).

## Deferred decisions

No current work is blocked by these choices. Reopen each when its trigger occurs, which may be before or after launch.

| Decision | Trigger | Where |
| --- | --- | --- |
| Institution for deposit of editions, as a fourth copy and second custody | There are testimonies to deposit | [Archive format](../specs/archive-format.md#copies-and-fixity); [institutional custodians](../research/institutional-custodians.md); #42 |
| Whether documentation and schemas are deposited on Zenodo | Same as above | [Institutional custodians](../research/institutional-custodians.md) |
| Who reviews moderation appeals | A second moderator joins | [Publishing rules](../legal/publishing-rules.md), "Asking for a review" |
| A standby transactional mail provider | Sign-in outages become a problem | [ADR 0015](../decisions/0015-backups-and-transactional-email.md), item 6 |
| WAL archiving, for a recovery point finer than a day | Daily loss becomes unacceptable | [ADR 0015](../decisions/0015-backups-and-transactional-email.md), item 5 |
| Moving the server away from OVHcloud | An account problem, or the project goes public at scale | [ADR 0014](../decisions/0014-provisional-vps-ovhcloud.md) |
| A region filter | Enough testimonies give a region | [Browsing and filters](../specs/browsing-and-filters.md#filters-offered) |
| Registry lock for the domain | Registrar risk increases or the ordinary lock proves insufficient | [Domain record](../operations/domain.md), "Pending" |
| Making a testimony anonymous when its account is closed | A contributor asks for it. Until then, the field withdrawal does it in two steps | [Retention schedule](../specs/retention.md#closing-an-account-while-keeping-the-testimony) |
