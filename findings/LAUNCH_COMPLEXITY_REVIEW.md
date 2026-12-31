# Launch complexity and residual-risk choices

## Scope and conclusion

{read: ../docs/plans/main.md; ../docs/constitution/mission.md; ../docs/constitution/continuity.md}
Assessment dated 2026-12-31. The founding purpose is a durable, accessible collection of human testimony, maintained by one person. The plan asks for light pre-publication moderation and a small operational interface or equivalent tooling, not a large CMS. It places the first archival pipeline before the annual cutoff, rather than making every archival operation a prerequisite to the first submission. The constitution nevertheless makes custody, working privacy rights, tested recovery and an independently intelligible archive real commitments. Low traffic reduces throughput needs; it does not make a privacy request or harmful publication inconsequential.

{inferred: founding intent and current specifications (read)}
The most useful simplification frontier is not "ignore rare failures". It is to give up session-wide convenience, parallel progress or early availability where those choices create multiple interacting mechanisms. Four candidates below are ordered by recommended decision priority, not measured development effort. These are proposals, not accepted changes. Existing ADRs and specifications remain binding. The owner requested specification analysis while implementation proceeds separately; this report does not assess code, completion status or implementation quality.

{read: ../docs/specs/launch-risk-frontier.md; ../docs/decisions/0022-restore-journal-and-closed-case-deletion.md; ../docs/decisions/0045-at-least-once-transactional-mail.md}
The recovery and notification simplifications already accepted are the baseline, not new savings credited to this assessment. The [frontier](../docs/specs/launch-risk-frontier.md#accepted-launch-simplifications) records subsequent owner selections; the following analysis describes the requirements as reviewed before those selections.

## F1. Replace session-wide staging with one confirmed action

### Need, current requirement and origin

{read: ../docs/plans/main.md#administration; ../docs/decisions/0034-private-back-office-and-action-history.md; ../docs/decisions/0039-staged-back-office-work.md; ../docs/specs/back-office.md#applying-decisions}
The need is safe operator action, a reasoned record, and a visible distinction between an attempt and success, without handwritten production SQL. [ADR 0039](../docs/decisions/0039-staged-back-office-work.md) and [Applying decisions](../docs/specs/back-office.md#applying-decisions) additionally prescribe split-view card tabs, a detailed fixed priority order, a server-session tray of decisions and application at session end, with an urgent single-action bypass. Each tray entry is still applied independently. Its rationale is the opportunity to review a session's choices before they take effect. This is an explicit accepted interface/workflow decision, not an audit recommendation that can simply be ignored. Commit `b40a8f8` introduces that choice; `93f12ac` subsequently narrows interruption and retry handling.

### Interaction and recommendation

{inferred: ADR 0039 and back-office applying-decisions rules (read)}
The tray adds a second representation of an intended decision, session expiry, stale staged candidates, apply/discard behavior, partial batch results and a separate urgent route. None replaces the underlying authorization, exact-candidate checks or durable case history. Interruption recovery concerns an action that has started, not the staging of actions that have not. Treating those as one requirement makes the convenience feature appear necessary for safety.

{inferred: preceding requirement analysis (inferred)}
**Recommend reopening ADR 0039 for launch:** one action with a confirmation showing its exact target, effect and reason; small task lists linking to details and named actions. Keep urgent work and deadlines conspicuous, stale-candidate refusal, meaningful completed/pending/failed outcomes, and durable follow-up for interrupted external work. Do not prescribe a replacement layout until the owner agrees its interface shape. Accept losing whole-session review/reordering and some moderation throughput. A mistaken confirmed action remains possible; the existing safeguards and reversibility policy still matter. Reopen batch staging when actual queue volume makes it useful.

{read: ../docs/constitution/moderation-principles.md; ../docs/specs/data-model/OperatorCase.md}
This changes operator convenience, not the constitutional requirement to record decisions and notify contributors. Approval would reopen ADR 0039, the back-office layout/application sections and the operating procedure. It need not reopen the case model or introduce a generic workflow engine. Previously settled interface work may need reconsideration; this report does not determine its implementation state.

## F2. Separate public collection from the first hosted-edition release

### Need, current requirement and origin

{read: ../docs/plans/main.md#phase-g-first-archival-pipeline; ../docs/constitution/archival-model.md; ../docs/decisions/0026-cumulative-editions-and-rehearsal-cutoff.md; ../docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md; ../docs/roadmap.md#before-public-collection}
The archive must outlive the website, and people must be able to keep verifiable copies. The first major cutoff is 2027-12-31, with a rehearsal before it. The [current roadmap](../docs/roadmap.md#before-public-collection) requires a verifiable builder before public collection. [ADR 0026](../docs/decisions/0026-cumulative-editions-and-rehearsal-cutoff.md) explicitly says a rehearsal is never published, served, registered or cited. [ADR 0033](../docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md) specifies frozen approved selections, restriction checks before release and privacy revisions based on the frozen predecessor, not today's collection. Its introduction in `5697318` is described as accepted first-release behavior. These are intentional archival choices, not merely audit advice.

### Interaction and recommendation

{read: ../docs/specs/deletion-lifecycle.md#testimony-withdrawal-procedure; ../docs/specs/deletion-lifecycle.md#privacy-revisions-of-editions; ../docs/specs/archive-format.md#building-and-validating; ../docs/specs/archive-format.md#copies-and-fixity; ../docs/decisions/0044-no-shared-cache-and-per-request-downloads.md}
Once an edition is hosted, a withdrawal or narrower correction must block affected downloads immediately, including direct URLs. A replacement must preserve unrelated frozen content, change only authorized records/renderings, pass validation and offline release steps, replace project-controlled copies and retain registry digests. Cumulative editions multiply the affected outputs over time. Release and restriction must coordinate even when the main database action, packaging, offline signing and notification cannot share one transaction.

{inferred: edition timing and copy requirements (read)}
**Recommend a distinct first-hosted-edition gate:** keep the builder, public-field exclusion checks and a private rehearsal before collection, but do not require a fully operated public edition-release service when no edition is hosted. Before the first real release, require demonstrated download blocking, withdrawal during build/release, frozen-predecessor privacy replacement and correction of every controlled copy. The first annual deadline remains. Accept an initial period without public bulk edition copies, less independent replication, and a later integration milestone. Recovery from server loss and live withdrawal remain launch requirements. Any retained rehearsal output containing real personal data remains a controlled copy that must be inventoried and erased; "private rehearsal" is not an exemption.

{inferred: current roadmap and ADR 0026 (read)}
This is principally a clarification or change of delivery timing, not proof of a contradiction: the documents do not clearly demand that an edition actually be hosted at collection launch. It only saves launch effort to the extent that full hosted-release integration was being treated as an immediate gate. It defers rather than removes that work. Approval should state the two completion conditions explicitly in the roadmap and applicable launch/edition procedures, without weakening ADR 0033 or the constitutional annual-edition and deletion promises. If the owner instead wants to drop frozen predecessors, cumulative editions or timely privacy replacements, that is a different archival decision requiring separate assessment.

## F3. Reconsider the broad appeal promise before simplifying deferred destruction

### Need, current requirement and origin

{read: ../docs/legal/publishing-rules.md#asking-for-a-review; ../docs/decisions/0038-defer-irreversible-moderation-effects.md; ../docs/specs/data-model/ModerationRecord.md#deferred-effects; ../docs/specs/reports.md#decisions-and-deadlines}
People need reasons and a way to challenge mistakes. The [publishing rules](../docs/legal/publishing-rules.md#asking-for-a-review) offer either side review of any decision within 30 days. Immediate destruction would make a successful review ineffective. [ADR 0038](../docs/decisions/0038-defer-irreversible-moderation-effects.md) therefore applies protection immediately but ordinarily defers irreversible refusal/removal until day 37, suspends destruction for registered appeals and provides cancel/apply-now operations. The [model](../docs/specs/data-model/ModerationRecord.md#deferred-effects) also covers an unreviewable never-published submission. Secrets and protocol-authorized disposals have immediate exceptions.

{read: ../docs/research/moderation-failures.md#what-this-changes-in-the-moderation-design; ../docs/decisions/0038-defer-irreversible-moderation-effects.md}
The research recommends a 30-day appeal using Mastodon as a precedent and describes the recommendation as voluntary. That is historical research, not a current legal determination. Commit `2df61c9` drafts the window as a proposal; `362ae4e` introduces ADR 0038 to reconcile the review promise with irreversible deletion. The resulting machinery is an explicit accepted response to a real conflict, not an unexplained audit invention.

### Interaction and recommendation

{inferred: ADR 0038; moderation model; retention; concurrency; deletion lifecycle (read)}
The chain is: broad review promise, retained bodies, scheduled/applied/cancelled decisions, contributor edit restrictions, appeal registration and locks, daily disposal, hold/purge exceptions, and off-server erasure records when disposal finally occurs. Case-file retention follows the same review period. Removing a timer leaves most of this graph intact. The daily job is already needed for other retention duties, so removing one scheduled task does not remove a scheduler from the system.

{inferred: preceding dependency chain (inferred)}
**Recommend a policy decision before any simplification:** either retain substantive reversibility for the full review window and accept its cost, or obtain legal assessment of a narrower reconsideration promise, with the exact covered decision types and consequences specified before approval. A narrower route could permit resubmission rather than restoration after some mistaken destructive decisions. It accepts lost text, loss of a prior publication state and reduced trust; it is not merely an internal optimization. Do not shorten or remove a legally required remedy or preserve less than an active hold requires. Conversely, do not claim that immediate public removal requires immediate destruction of all private evidence.

{inferred: existing state and retention requirements (read)}
A conservative alternative is custodian-reviewed final disposal after the window, with a due-work list and a bounded retention limit agreed in the privacy review. It avoids automatic execution before a late email has been checked, but saves less and adds attention, backlog and excess-retention risk. Do not replace the current deadline with indefinite retention or add a new disposal workflow without first judging its net cost.

{read: ../docs/constitution/moderation-principles.md; ../docs/constitution/deletion-philosophy.md; ../docs/README.md#legal-drafts}
Fair reasons and practical deletion remain constitutional commitments. Legal drafts are not evidence of publication. A change would reopen ADR 0038, publishing rules, reports, moderation/retention models, contributor messages and procedures together. Whether applicable law requires particular redress or evidence retention needs separate assessment; owner acceptance of product risk cannot decide that question.

## F4. Require direct parental confirmation before moderation

### Need, current requirement and origin

{read: ../docs/constitution/privacy-assumptions.md; ../docs/decisions/0013-legal-bases-and-minors.md; ../docs/decisions/0042-parallel-parental-confirmation.md; ../docs/specs/concurrency.md#conflicts-and-their-resolution}
Including young people with appropriate authorization is intentional. [ADR 0042](../docs/decisions/0042-parallel-parental-confirmation.md) additionally chooses parallel confirmation and moderation: whichever completes second can install the candidate, and an approved candidate waiting for confirmation gets an "Awaiting parent" tab. Confirmation is tied to the exact candidate until standing authorization exists. The ADR also governs expiry, invalidation, parental withdrawal and age conflicts. Commit `7758ce3` explicitly chooses parallel progress so neither participant waits for the other; it does not establish a legal requirement for parallel execution.

### Interaction and recommendation

{inferred: ADR 0042 and concurrency requirements (read)}
Parallel progress creates two paths capable of publication, with the same candidate checks, public allocation/recovery effects and both race orders to reason about. Expiry or a changed candidate can occur after moderator approval. This is useful responsiveness, but not necessary to the underlying two approvals.

{inferred: preceding dependency analysis (inferred)}
**Lower-priority recommendation:** where direct parental confirmation is needed, obtain it before putting that exact candidate into the review queue; only moderator approval installs it. Preserve invalidation on edit, request expiry, standing authorization, parental withdrawal, and the protective hide on an under-16 declaration conflicting with a self-consented baseline. Accept longer publication delay and no parallel work. This removes one publication path and approved-awaiting-parent handling, not ordinary edit/withdrawal races or the consent system. Reopen parallel progress if measured waiting time warrants it.

{read: ../docs/decisions/0042-parallel-parental-confirmation.md; ../docs/constitution/privacy-assumptions.md}
Approval would reopen ADR 0042, revision/testimony transitions, the parental request model, concurrency cases, back-office waiting views and related messages. Consent wording, access to the unpublished candidate and retention still need privacy review. This is not a proposal to exclude minors or weaken authorization. Its savings are narrower than F1 and F2 because standing consent and later withdrawal still exist.

## Recovery, notifications and exceptional failures: preserve the simplified ceiling

{read: ../docs/specs/launch-risk-frontier.md#recovery; ../docs/specs/deletion-lifecycle.md#backups; ../docs/decisions/0022-restore-journal-and-closed-case-deletion.md}
Recovery began with preventing a restored snapshot from undoing erasure. The current contract also protects restrictions, holds and testimony/revision allocation floors. Commit `73cf17c` establishes independent off-server recovery; `218fc52` explicitly extends coverage to every erase-order operation, including never-published submissions; `20e8511` replaces the mandatory full-state chain/head-adoption protocol with a typed log and custodian-led reconciliation. The broader guarantees have consequences, but they are now explicit requirements. The accepted frontier permits downtime and manual investigation; it does not require automatic reconstruction of every lawful intermediate state.

{inferred: current recovery boundary (read)}
Do not turn every ambiguous action into a new online coordination guarantee. Keep affected output unavailable while the custodian reconciles it. A typed record alone neither proves a database commit nor authorizes erasure through a hold. Conversely, globally serialized replay, automatic restoration of every lifted restriction, exhaustive detection of silent provider omissions and a general workflow engine are not established requirements here. No new recovery weakening is recommended in this pass: dropping allocation floors or never-published erasure coverage would accept different losses and needs its own concrete proposal and privacy/citation assessment. Storage selection and a real recovery drill remain work, not reasons to recreate the discarded protocol.

{read: ../docs/decisions/0045-at-least-once-transactional-mail.md; ../docs/specs/data-model/OutboxMessage.md; ../docs/specs/back-office.md#health-checks; ../docs/specs/reports.md#what-a-report-triggers; back-on-track/NOTIFICATION_INTERACTION_CONTRACT.md}
For notifications the accepted chain is now committed intent, immediate attempt, visible uncertain outcome, independent monitoring and manual investigation/retry. Urgent reports still require an immediate external alert. There is no scheduled sender or automatic lease reclamation. The interaction-contract finding proposes additional coordination details and identifies open evidence/recipient questions; those proposals are not themselves a new specification. Do not infer exactly-once delivery, automatic recovery, or completion of all privacy work from mail acceptance. Preserve the constitutional outcome/reason notice and assess actual notice duties separately. There is not enough documentary basis here to recommend deleting the durable outbox merely because traffic is low.

## Other checks and limits

## Follow-up: legal boundary for moderation review

{read: Digital Services Act; European Commission transparency database legal information}
Checked 2026-12-31. The [Digital Services Act](https://eur-lex.europa.eu/eli/reg/2022/2065)'s Article 20 specifies an internal complaint system available for at least six months for covered online-platform decisions. Article 19 exempts qualifying micro or small enterprise providers from the relevant section, subject to its qualifications. Article 17 separately requires covered hosting providers to explain available redress in statements of reasons. The European Commission describes that distinction in its [transparency database legal information](https://transparency.dsa.ec.europa.eu/page/legal-information). Neither the 30-day project promise nor a conclusion that this individual operator qualifies for the exemption follows automatically from those provisions.

{inferred: DSA Articles 16, 17, 19 and 20 (read); ../docs/constitution/moderation-principles.md (read)}
Before narrowing the promise, determine whether the service is within the DSA's scope, whether the operator qualifies for the Article 19 exemption and whether another applicable law or public commitment provides a remedy. Separately assess notices and reasons under Articles 16 and 17 and preservation, privacy and retention duties. The constitution requires reasons and fair treatment but does not itself specify the 30-day period. A shorter window is not necessarily compliant merely because it was historically described as voluntary, and the six-month rule must not be presented as automatically applying to this project. The current review promise and ADR 0038 remain unchanged pending that assessment and a specific owner decision.

{read: ../docs/decisions/0046-pure-lifecycle-core.md; ../docs/specs/archive-format.md#integrity-and-signature}
Two further expensive-looking choices were considered but not prioritized: the pure lifecycle core plus adapter/agreement tests is explicitly accepted in ADR 0046, and package signatures authenticate the publisher in a way checksums alone do not. Neither should be removed merely to reduce a mechanism count. Revisit the core after behavioral simplifications settle; consider signature deferral only as a separate acceptance of weaker publisher authentication. No code change or reversal is recommended here.

{read: ../docs/procedures/prepare-annual-edition.md; ../docs/specs/archive-format.md#copies-and-fixity}
The annual procedure instructs placement at three sites. The archive format formerly described two copies as existing today while leaving the third site pending. The intended first two locations are now described as planned, and the third-site selection remains due before the annual procedure places the three copies. This is separate from VPS and backup-provider provisioning: the object-locked database backup is not an edition copy. It is not evidence that cumulative editions or privacy revisions contradict the founding purpose.

{verified: git status --short at the start of this assessment returned no changes}
The initial working tree was clean. Review covered the founding plan, relevant constitution, current specifications/ADRs, selected operational and legal drafts, findings and targeted Git history. The public Project could not be opened; linked open issues were inspected, but board status was not verified. These sources do not establish original owner intent beyond recorded choices. No legal compliance determination, provider check, recovery drill, runtime test or implementation audit is claimed. No requirement or accepted risk is changed by this assessment.
