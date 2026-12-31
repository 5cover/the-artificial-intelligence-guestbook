# Launch risk frontier

## Recovery

The first release must recover from ordinary server loss without knowingly restoring a withdrawn testimony, exposing restricted content or reusing an issued public testimony ID or revision number. The independently recoverable log and offline reconciliation in [Backups](deletion-lifecycle.md#backups) serve this purpose. The custodian must be able to understand, rehearse and carry out recovery; a general automatic replay engine is not required.

The accepted recovery boundary includes these losses and limits:

- Submissions, edits, identification evidence and other data created after the last usable backup may be lost. A successful daily backup targets up to one day of loss; an older or unusable backup can mean more. The log does not reconstruct missing identification records. Whether this recovery-point risk meets applicable identification-record retention duties remains for pre-launch legal review; this boundary does not decide legal compliance.
- Recovery can require manual investigation and extended downtime. An ambiguous or exceptional case can keep the service offline or an affected edition unavailable. An authorized rare correction that cannot safely be reconstructed is handled manually, with the affected output unavailable.
- A safe edition replacement or later lawful edit created after the backup may be lost. Where authorized, a privacy revision may omit the affected testimony instead of reconstructing a missing replacement.
- A syntactically valid but stale log may omit an unknown later record. The selected storage and recovery procedure must state the evidence of currency and its limits. There is no promise to detect every silent provider omission, simultaneous failure or loss of both independent copies; a hash chain alone cannot prove that a later suffix is not missing.

This boundary does not accept knowingly republishing withdrawn or restricted content, disregarding an active hold, reusing a recorded public testimony ID or revision number, or claiming successful recovery when required information is known to be missing. It does not permit erased content in the log, waive deletion across project-controlled copies or the backup expiry window, or replace the required pre-launch and periodic deletion and recovery tests. The constitution and applicable law remain binding.

Add a recovery mechanism only when it addresses a concrete failure within this boundary or meets a binding requirement or applicable law, and is proportionate to its implementation, testing and ongoing custodial cost. Document what it protects and what remains lost if it fails. Prefer a manual procedure and temporary unavailability when those meet the objective; do not automate every imaginable failure. This test does not authorize noncompliance with a binding rule.

## Notifications

The first release accepts that a crash or an uncertain provider response can leave a notice delayed and its outcome unknown until the custodian investigates. A manual resend can produce a duplicate, and the original outcome might remain unknowable. Provider acceptance is not proof that the recipient received or read the message.

This boundary does not accept silently treating an unknown outcome as a successful send, silently discarding an unresolved notice, or waiving applicable notification duties. Known transient failures are retried manually under the [outbox rules](data-model/OutboxMessage.md). The custodian must be able to identify unresolved messages and act without handwritten SQL; monitoring must surface interrupted or uncertain work through a channel independent of the project's mail provider. Preserve the immediate external urgent-report alert, including when the back office is unavailable ([reports](reports.md#what-a-report-triggers); [health checks](back-office.md#health-checks)). Before launch, test the alert and operational response and review whether manual handling and its response times meet applicable notice obligations. The accepted delay is not a determination of legal compliance.

## Accepted launch simplifications

The owner selected individual back-office actions, a separate first-hosted-edition gate, and direct parental confirmation before moderation. Their accepted consequences and governing details are recorded in [ADR 0039](../decisions/0039-staged-back-office-work.md), the [roadmap](../roadmap.md#before-the-first-hosted-edition), and [ADR 0042](../decisions/0042-parallel-parental-confirmation.md). The [launch complexity review](../../findings/LAUNCH_COMPLEXITY_REVIEW.md) preserves the nonbinding assessment and origins.

## Review and disposal candidate

The [appeal simplification assessment](../../findings/APPEAL_SIMPLIFICATION_ASSESSMENT.md) examines a narrower reconsideration route for ordinary refusals of never-published submissions. It may require contributors to supply erased text again, and it has not been accepted. Legal applicability, permissible retention and the scope of any mandatory remedy need assessment before a choice. The existing review promise and deferred-destruction rules remain in force.

## Other accepted residual risks

- A single VPS is a single point of failure. Recovery relies on tested backups.
- A determined, well-resourced spammer can still create accounts. Moderation is the final barrier, and its capacity is the binding constraint.
- Copies of editions downloaded by third parties cannot be recalled (deletion philosophy).
- The custodian is a single person. Their account security is the project's security.
- The domain, mailbox and server share a provider; a provider account lock can disrupt all three despite account security measures ([ADR 0014](../decisions/0014-provisional-vps-ovhcloud.md)).
- A browser-saved draft can be read by another person using the same browser profile, lost when browser storage is lost, or unavailable on another device ([ADR 0035](../decisions/0035-browser-only-drafts.md)).
- Someone with access to a parent's email during a confirmation link's lifetime can read the unpublished testimony and submit confirmation. Mailbox access and a different email address do not prove parental authority; its assurance remains subject to pre-launch review ([ADR 0042](../decisions/0042-parallel-parental-confirmation.md)).
- Moderator TOTP does not provide phishing resistance; the launch arrangement depends on the custodian recognizing and using the correct site ([ADR 0025](../decisions/0025-moderator-totp-and-recorded-destructive-actions.md)).
