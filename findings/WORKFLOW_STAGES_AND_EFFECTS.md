# Workflow stages and ordering effects

## Purpose and status

{read: ../docs/decisions/0039-staged-back-office-work.md; ../docs/specs/back-office.md; ../docs/specs/deletion-lifecycle.md} This owner-requested design note records a proposed convention for consequential workflows. It is not a binding specification or a claim that the prototype implements it. ADR 0039 and the back-office specification already put statement emails after the database commit, but their claim that a failed operation leaves nothing changed needs reconciliation with the withdrawal procedure's required external protective steps.

## Ordering principle

{inferred: owner's request; ADR 0039 and deletion lifecycle (read)} Prefer to validate and perform work that can safely be abandoned or rolled back before work that is irreversible or externally visible. Group database changes that must succeed together in a short database transaction. Send completion emails after the underlying result is committed and verified; retain a durable, minimal record of the notification to send. Acknowledgments and urgent notices can have a different purpose and need not wait for final completion, but must describe only what has actually happened.

{inferred: deletion lifecycle (read)} This is a priority, not a universal instruction to commit the main database mutation before every external effect. Reversibility, dependencies, and safety govern the order. For example, the current withdrawal specification requires blocking affected hosted editions and durably recording an independent replay instruction before committing erasure. Blocking output is a protective external effect: keep it in place if later steps fail. An already committed database transaction cannot be rolled back by a later transaction; a compensating action is a new change and is not necessarily a true undo.

## Current-step model

{inferred: owner's request} For work that needs to survive interruptions or human follow-up, persist a meaningful current stage before executing its action. The stage names the action to examine next, not a claim that it has finished. Advance to the next stage only after the current action's required success evidence is durable. A final `complete` state asserts that the workflow's stated completion conditions are met. Keep domain state, workflow progress, independent holds, and notification delivery distinct; they answer different questions.

{inferred: cross-system operations and crash boundaries (read)} A recorded current stage locates the uncertain boundary; it does not always identify exactly what failed or prove the action did not happen. The process may stop before the action, during it, or after it succeeded but before the next stage was recorded. When the effect and the stage transition share one database transaction, a rollback or commit can establish more. When an external system is involved, inspect independent evidence where possible. If the result cannot be established, leave it uncertain and require custodian reconciliation rather than silently treating it as success or repeating a potentially harmful action.

{inferred: owner's request; deletion lifecycle (read)} Each meaningful stage should have an owner-readable purpose, preconditions, action, required evidence for advancement, failure or uncertainty outcome, safe inspection and permitted recovery actions. Record an operation identifier and the minimum diagnostic data needed, without retaining erased content. Unexpected ambiguous failures stop for review. Ordinary, anticipated retries may be specified for particular steps when they are safe; no generic automatic retry follows from this convention. A stage stored only in the operational database is lost if a restore uses an older snapshot; the independent journal is a separate, deliberately limited recovery mechanism, not a full copy of the case.

## Example: withdrawal

{read: ../docs/specs/deletion-lifecycle.md#testimony-withdrawal-procedure; ../docs/specs/deletion-lifecycle.md#backups} The following illustrates the current specification's major dependencies; names and representation are proposals, not an agreed API or complete procedure.

Current stage|Action|Evidence before advancing|Failure or uncertainty
---|---|---|---
Block affected hosting|Disable the affected hosted editions.|Verify the relevant hosting control reports the block effective.|Keep the case open; do not claim exposure is blocked. Investigate the actual hosting state.
Record recovery instruction|Persist and verify the independent instruction.|Evidence that the instruction is durably available independently of the server.|Do not commit erasure requiring that instruction; keep protective blocks in place.
Apply withdrawal|In a database transaction, apply the permitted withdrawal and persist the next stage and required local records together.|Database commit establishes the withdrawal and its recorded progress together.|Rollback leaves this database transaction unapplied; independently recorded earlier effects remain. Check holds and authorization before any recovery action.
Follow up|Verify and address public derivatives, withdrawal list, privacy revisions and required notifications.|The relevant required results are recorded; a pending external or human task remains visible.|Distinguish incomplete work from an unknown external result; investigate as appropriate.
Complete|No action is implied by entering this state.|The workflow's specified completion criteria have been met, including required follow-up.|Do not enter this state merely because a request was accepted or its database mutation committed.

{inferred: separate systems and stages above (read)} For example, if the system is in `block affected hosting` after a crash, the block might have failed or succeeded just before the crash. The stage tells the custodian where to look, not which of those occurred. If the mail provider accepts a message but the process stops before recording that fact, the delivery result is likewise uncertain: retrying may duplicate the message. A message accepted by a provider is not proof of delivery or reading.

## Boundaries and checks

{inferred: owner's proportionality convention; ADR 0039 and deletion lifecycle (read)} Do not create a durable multi-stage process for every function or transaction. Use it where a crash, a separate system, a deadline, or human follow-up makes progress and recovery meaningful. Keep the substantive orchestration visible in the named operation, not scattered across unrelated handlers. The exact stages depend on the operation, and one workflow's stages must not be forced onto another.

{inferred: current-step model above (inferred)} Before adopting an implementation, test failure immediately before the action, after the external action but before stage advancement, after the advancement, and after a database rollback or commit. Check that the recorded stage is interpretable, externally visible claims are accurate, protective blocks remain effective, and ambiguous actions are not automatically repeated. Test restore from an older snapshot separately: a stage in the operational database is not independent recovery evidence. These are proposed tests, not tests performed for this note.

{read: ../docs/decisions/0039-staged-back-office-work.md; ../docs/specs/back-office.md; ../docs/specs/deletion-lifecycle.md#backups} The existing binding documents also describe safe retry and automatic replay. The owner's preference for manual reconciliation of unexpected ambiguous failures needs to be reconciled with those statements and with required replay before reopening; this note does not silently amend them. The appropriate procedure should offer inspection and possible actions without prescribing an automatic flowchart for every failure.
