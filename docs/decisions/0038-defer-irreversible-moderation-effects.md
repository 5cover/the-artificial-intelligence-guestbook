# 0038. Review and irreversible moderation effects

## Context

The publishing rules let either side ask for review of a decision within 30 days. A withdrawn published testimony does not return to published, so deleting it immediately would prevent a successful review from restoring it. Ordinary refusal of a never-published submission is different: the contributor can provide the text again for reconsideration, at the cost of losing the project-held original.

Removal remains necessary for a legal obligation to delete published content or a published testimony whose whole substance breaks a rule. Most other decisions can be undone by another decision. The daily retention job can apply deferred effects without a separate scheduler.

## Decision

1. An ordinary `refuse` of a never-published submission removes it from the review queue and erases its content promptly under the erase order and independent recovery-log rules. An active legal hold or authorized preservation requirement takes precedence; keep the material inaccessible and complete erasure when allowed. Record the decision, send its statement of reasons where lawful, and never describe erasure as complete before its required steps succeed. There is no public ID or tombstone.
2. A contributor may request review of the refusal within the existing 30-day window. Explain that the project may have erased the submission and that the contributor must provide the text again if needed for substantive reconsideration. Register the request and respond with reasons. A successful review does not reconstruct the erased submission or bypass account restrictions, consent or ordinary publication review. This approach and the applicable legal requirements remain subject to the pre-launch privacy and legal review.
3. For an `unreviewable` never-published submission and a `remove` of published testimony, the protective effect takes place at once and the irreversible effect falls due 7 days after the 30-day review window closes. A secret purge and a disposal authorized under the illegal-content protocol cannot wait. While an `unreviewable` closure is scheduled, the submission stays private and the contributor can cancel it but not edit it. While a removal is scheduled, the testimony is hidden and the contributor can withdraw it but not edit it.
4. The deferral is a state of the moderation record (`scheduled`, `applied` or `cancelled`) with its due instant. The daily retention job applies due records through the same domain operations as immediate decisions.
5. A registered review request opens an `appeal` case and suspends the scheduled effect on that target until the case closes. The custodian closes it with **cancel**, for an upheld request or mistake, returning the item to review, or **apply now**, when the review confirms the decision. No separate review decision code is recorded; the appeal case and decision record together are the history.
6. An `approve` decision targeting the retained safe approved revision restores a testimony hidden by mistake. No separate restore decision exists.
7. Illegal-content case files are deleted when the case and applicable review period end. That period ends 7 days after the 30-day window, and a registered review request extends it until review concludes, unless a specific preservation duty or claim requires selected evidence.

## Consequences

- An ordinary refusal does not retain the submission for review. A person without a copy may lose their text and may be unable to obtain substantive reconsideration of it.
- An unreviewable submission stays private for up to 37 days or longer during review. Removal of published material is a hide followed, after the delay, by withdrawal.
- A refused submission releases its testimony slot after erasure, subject to account restrictions. The custodian must register review requests and respond even if the refused content is no longer available.
