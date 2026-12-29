# Run the pre-launch privacy and security review

## Inputs

Use the release candidate and its deployment configuration, the French and English legal texts, the processing register, the provider and data inventory, and synthetic test accounts and testimonies. [ADR 0007](../decisions/0007-privacy-review-path.md) defines the owner self-review and data protection impact assessment (DPIA) using the CNIL PIA tool. [Issue #19](https://github.com/5cover/the-artificial-intelligence-guestbook/issues/19) tracks preparing the documents; [issue #34](https://github.com/5cover/the-artificial-intelligence-guestbook/issues/34) tracks passing this review.

## Questions to answer

For each question, record the answer, its source or deployment evidence, and any change required. Start from the accepted decisions. If the evidence contradicts one, update the governing ADR, specification or legal text rather than leaving a conflicting answer in the review record.

- **Hosting and identification records:** Does the free, non-commercial archive fall within the hosting rules it plans to follow? Does the actual inventory across the app, proxy and providers support the proposed fields and clocks, no persistent originating IP collection, and no retained identification record for accounts that never contributed? Compare [ADR 0013](../decisions/0013-legal-bases-and-minors.md), [ADR 0037](../decisions/0037-first-release-identification-records.md) and [ADR 0036](../decisions/0036-create-accounts-at-first-sign-in.md) against the deployed configuration.
- **Access and recovery:** Which retained identification records may or must be included in a verified person's export? Resolve the conflict between the authority-only rule and the export specification. If an account closes after the last daily backup and the server is then lost, is losing the new retention record acceptable? Use the result of that synthetic restore scenario, not just the configured backup cadence. See the [identification-data follow-up](../research/legal-landscape.md#follow-up-2026-12-29-access-storage-and-recovery).
- **Consent and age evidence:** Do the actual French and English submission wording and action provide explicit consent for sensitive self-disclosure? After withdrawal, does the minimal consent record need to keep the declared age band? Review the rendered forms and retained fields against [ADR 0013](../decisions/0013-legal-bases-and-minors.md).
- **Parental authorization:** Is a link sent to an address different from the contributor's, plus a declaration of authority, proportionate for this service? Is standing authorization for later moderated revisions of the same testimony and purpose proportionate? Check the exact-revision prompt, receipt and lost-link withdrawal route against [ADR 0042](../decisions/0042-parallel-parental-confirmation.md).
- **Withdrawal and editions:** Do the final terms distinguish removal from copies the project controls from the limits on recalling third-party downloads and mirrors? Compare what the terms promise with [ADR 0009](../decisions/0009-testimony-licensing.md) and the [deletion lifecycle](../specs/deletion-lifecycle.md).
- **Browser drafts:** Does the browser-storage consent exemption cover the actual autosave behavior, including the seven-day expiry? Check what the browser stores, how it clears the draft and what the contributor is told against [ADR 0035](../decisions/0035-browser-only-drafts.md).

## Checks to run

1. Reconcile the public texts and processing register with the actual fields, recipients, processors, transfers and retention. Verify the publisher notice uses the route already selected in [ADR 0004](../decisions/0004-operator-identity.md). Complete the DPIA and record the owner's decision on residual risks, especially for contributors under 16, sensitive self-disclosure, and copies outside the project's control.
2. Review security on the deployed candidate against the [threat model](../specs/threat-model.md). Verify private operator access, separation of public and private data, link handling, and actual logging and browser storage. Record what was tested and which deployment it covered.
3. Exercise a verified access request and an end-to-end withdrawal using synthetic data. Check live pages, JSON, search, tombstones, withdrawal-list membership, and affected hosted downloads against the [deletion inventory](../specs/deletion-lifecycle.md#inventory-of-places). Record separately what the project cannot remove from third-party copies.
4. Run the [recovery rehearsal](rehearse-recovery-and-deletion.md) from a backup taken before the protective action. Include the post-backup account closure scenario above, and check that restoration does not reopen access or restart retention clocks.

## Outputs and success criteria

Record the answers and supporting evidence, the DPIA outcome, the deployed security and deletion checks, and any remaining blockers. Keep personal data and secrets out of the review record. If the available evidence cannot responsibly settle a legal question, state the specific question for targeted consultation under ADR 0007. Do not start public collection until the legal texts are published, the deployed checks pass, and the owner records the review outcome.
