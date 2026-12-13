# 0038. Defer the irreversible effects of moderation decisions

Status: Accepted (2026-12-13)

## Context

The publishing rules let either side ask for a review of any decision within 30 days. Two decisions made a successful review impossible. A final refusal cleared the submission's content at once, and no retention row covered it. A removal withdrew a published testimony, and nothing leads from `withdrawn` back to `published`. The decision list also had no way to restore a testimony hidden by mistake.

Removal remains necessary although published content was reviewed before publication, for two cases no other decision serves. The first is a legal obligation to delete published content: a court decision, an authority's removal order, or the illegal-content protocol's disposal at the end of a legal hold. The second is a published testimony whose whole substance breaks a rule, so that no correction can fix it. Review is fallible, and the DSA notice mechanism exists for content already published. Hiding for correction alone would keep such content stored indefinitely and leave its disposal to the contributor.

Most decisions can already be undone by another decision: an approval restores a hide, `lift-restriction` ends a restriction, `lift-hold` ends a hold. Deleting a superseded body on approval follows the contributor's own edit; delaying it would keep personal data they removed, and delaying approval would delay every publication.

PostgreSQL has no built-in job scheduler. The pg_cron extension adds one but runs SQL in the database, which would put domain rules in the persistence layer, contrary to [ADR 0006](0006-archive-first-replaceable-application.md) and the data model's constraint rules. [ADR 0010](0010-stack-django-postgresql.md) already runs jobs with systemd timers and management commands, and the retention schedule already has one daily job.

## Decision

1. A moderation decision whose effect cannot be undone by another decision takes its protective effect at once and its irreversible effect later. The exceptions are a secret purge and a disposal authorized under the illegal-content protocol, which cannot wait. In the first release the deferred decisions are `refuse` and `remove`, and any later decision of the same nature falls under this rule.
2. The irreversible effect falls due 7 days after the 30-day review window closes. Review requests arrive by email and take effect only once the custodian registers them; the grace period keeps a request sent on the last day from finding its subject already deleted. The contributor is told about the 30-day window.
3. While a refusal is scheduled, the submission leaves the review queue and stays private, and the contributor can cancel it but not edit it. While a removal is scheduled, the testimony is hidden as for a correction, and the contributor can withdraw it but not edit it.
4. The deferral is a state of the moderation record (`scheduled`, `applied` or `cancelled`) with its due instant. No separate scheduler or table is introduced. The existing daily job applies due records through the same domain operations as immediate decisions.
5. A registered review request opens an `appeal` case on the same target and suspends the deferred effect until the case closes. The custodian closes it with one of two operations on the scheduled decision: **cancel**, for an upheld request or a mistake, which returns the item to review; or **apply now**, when the review confirms the decision. No separate review decision code is recorded; the appeal case and the decision record together are the history.
6. An `approve` decision targeting the retained safe approved revision restores a testimony hidden by mistake. No separate restore decision exists.
7. The same grace period governs illegal-content case files, which are deleted when the case and any review period end. That period ends 7 days after the 30-day window, and a registered review request extends it until the review concludes.

## Consequences

- Refused content is kept privately for up to 37 days, or longer while a review is open. Removal is a hide followed, after the delay, by withdrawal.
- The moderation procedure states when each decision is used, without claiming that unusual cases never need judgment.
- A spammer cannot re-enter the queue by editing a refused submission, and a refused contributor's single testimony slot stays occupied until the deletion runs or they cancel.
- The custodian must register review requests in the back office. A request read after the due date is still answered, but by then the content is gone.
