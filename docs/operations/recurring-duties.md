# Recurring duties

Readiness: Draft. This calendar becomes binding at launch.

Issue: #33

This calendar says when to run each procedure. The linked [procedures](../procedures/README.md) hold the inputs, steps, outputs and success criteria. Automate duties a script can check and alert the custodian on failure; automation does not remove the duty ([continuity](../constitution/continuity.md), "Design for one person" 2).

| When | Procedure |
| --- | --- |
| On a submission, request, notice, abuse report, security advisory, alert or suspected breach | [Respond to service events](../procedures/respond-to-service-events.md) |
| Daily, weekly and monthly | [Check the live service](../procedures/check-live-service.md), using the steps for the applicable cadence |
| Monthly | [Use the project mailbox](../procedures/project-mailbox-and-dmarc.md#retention-review), deleting other correspondence that reached 11 months |
| Monthly if verified withdrawals affect hosted editions, or when a completed secret purge has a safe replacement or omission ready; withdrawal batches are within 30 days of the oldest request included, while affected secret-bearing downloads are disabled immediately | [Publish privacy revisions](../procedures/publish-privacy-revisions.md) |
| Yearly, suggested January to February | [Prepare the annual edition](../procedures/prepare-annual-edition.md), including the pre-edition recovery and deletion drill, context and shelf review, fixity check and edition drill |
| After an edition copy migration | [Check edition copies](../procedures/prepare-annual-edition.md#check-edition-copies) |
| Yearly; domain checks before the registration anniversary | [Review the project's custody arrangements](../procedures/review-custody.md) |

## Before public launch

- Complete the privacy and security review gate (#34).
- Extend the domain registration to at least 5 years ([ADR 0008](../decisions/0008-canonical-domain.md)).
- Establish succession arrangements (#33).
- Run the [recovery and deletion drill](../procedures/rehearse-recovery-and-deletion.md).
- Produce a rehearsal edition locally ([environments and test data](../specs/environments-and-test-data.md#rehearsals-and-drills)).
- Reset production to empty, after the drill and before opening ([environments and test data](../specs/environments-and-test-data.md#launch-reset)).
