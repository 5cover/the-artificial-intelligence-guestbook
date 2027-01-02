# The task stack

This file records the active reconciliation task stack: the work being pursued, why each task matters, and what must happen before work can return to it. Each numbered section is a stack item; when a task requires another task first, add that dependency as a new section at the bottom, and remove it when completed, recording its outcome or linking to the relevant result in its parent. Name dependencies and affected documents so that changes can be carried through and documentation kept current. Keep the stack structured and updated as work progresses, including the current state, blockers, and next action, so it remains useful after an interruption or handover.

## 1. Original goal: make the application maintainable by component

{read: findings/back-on-track/APP_RECONCILIATION.md; your original instruction} You asked for a **structural migration**, in reviewable commits, so that components can be understood, changed and, when necessary, replaced without rebuilding the application. The archive remains the primary deliverable; this work is intended to make the application a responsible, replaceable front end for it.

{read: findings/back-on-track/APP_RECONCILIATION.md; git history} The [reconciliation report](APP_RECONCILIATION.md) is the migration plan. Some structural changes have landed, notably `212f359`, which separates case-record operations from back-office action dispatch. **The migration is not complete**: lifecycle extraction, cross-component ownership, and shared coordination still have unmet acceptance criteria.

## 2. First requested step: perform the migration

{read: findings/back-on-track/APP_RECONCILIATION.md#minimal-structural-migration-plan; docs/memory/component-ownership-baseline.md} The plan breaks this into M0-M5. In practical terms, it starts by making checks reproducible and deciding who owns each cross-component fact; then it creates usable boundaries, extracts lifecycle decisions, repairs coordination, and verifies component handoffs. It permits parallel work where a component's own prerequisites are satisfied; it does not require every M1 item to finish before all other work.

{read: docs/memory/component-ownership-baseline.md; findings/components/migration-inventory.md; findings/components/protection-coordination.md}

- **Established:** you approved three ownership directions: lifecycle owns publication protection; case records are separate from action dispatch; notifications own delivery evidence, with lifecycle completion coordinated through a callback. They are recorded in [the ownership baseline](../../docs/memory/component-ownership-baseline.md). Checks run, and the legacy database was inventoried without resetting it.
- **Partly implemented:** the case-record boundary was extracted in `212f359`; consistent edition capture and a guarded handoff were added in `b0f0fd5`. Lifecycle-owned publication-protection records now replace withdrawal-owned flags as the local public-eligibility authority; notification completion and moderation content pass through composition.
- **Unfinished:** the approved directions are not yet complete working contracts. Protection clearing, recovery integration, other notification dependencies, lifecycle extraction and coordination remain incomplete. The [legacy database history](../components/migration-inventory.md) also has a migration discrepancy and unconfirmed data provenance, so it has not been repaired or migrated.

**Why this matters:** a boundary is useful only if a component can make its decisions without reaching into another component's private tables, while still keeping operations atomic and safe under concurrency.

## 3. Decision made during migration: simplify recovery

{read: docs/specs/deletion-lifecycle.md#backups; docs/specs/launch-risk-frontier.md#recovery; findings/components/typed-recovery-log.md} Recovery uses **one log with typed records** and a binding, proportionate risk frontier. Revision floors and a separate runtime journal key remain part of the requirements.

{read: findings/components/typed-recovery-log.md; findings/back-on-track/APP_RECONCILIATION.md} The implementation is still partial. A never-published erasure record can be staged as an unresolved manual recovery case without deleting content or creating a tombstone; published-withdrawal replay rejects inventories containing that scope until coordinated handling exists. The writer, decision identity, actual removal and reopening procedure remain unfinished. A refusal writer depends on a common journal ordering contract: existing writers use advisory locks prohibited by the concurrency specification, and the withdrawal instruction table cannot safely reuse moderation-decision IDs. A candidate replacement retains the sequence for unique positions and relies on target locks rather than global ordering; account and edition interactions and cutover need proof before implementation. The [typed recovery log assessment](../components/typed-recovery-log.md) describes its limits.

{read: ../components/typed-recovery-log.md#m1-erasure-transaction-handoff} The erasure handoff identifies the sanctioned journal entry points, actual commit boundary, exact target and uncertain confirmation behavior. Withdrawal, recovery and lifecycle reviews must account for it at their stable handoffs; journal coordination and recovery verification remain M4 work.

{read: ../../app/core/erasure.py; ../../app/privacy_service/operations.py; ../../app/recovery_service/restore.py; ../../docs/specs/deletion-lifecycle.md#erase-order} Published-withdrawal testimony, consent and revision mutation now belongs to lifecycle; privacy still owns snapshot and confirmation handling, and recovery still calls the privacy composition. The confirmation deletion moved immediately before lifecycle mutation in the same transaction. Parental requests are now deleted before consent reduction as specified; the remaining erase-order steps, pure plan and recovery proof are not established by this change.

**Why this matters:** recovery must prevent a restored backup from silently undoing known erasures or protections, within the losses and operational burden you explicitly accepted.

## 4. Second and third requested steps: stabilize, then review components

{read: findings/components/rendering-contract.md; findings/components/archive-records-contract.md; git history} I carried out component reviews, fixes, and provisional freezes while migration work was still incomplete. For example, rendering and offline archive-record contracts were provisionally frozen (`9445dee`, `085be07`); archive and bag-builder defects were subsequently fixed, including `a7f1ccb` and `ba164e7`.

{inferred: your requested sequence, the plan's parallel-work provisions, and the cited commits, all read} This needs a careful distinction: the **migration plan allowed** some independent offline work in parallel, but I did not keep your overarching sequence clear or demonstrate that each review used a stable applicable contract. Those reviews and fixes are preserved, not discarded. They may need to be revisited where migration changes their contracts, dependencies or assumptions.

**Why the sequence matters:** once the structural baseline is stable, an independent reviewer can judge one component against a known contract without having to reconstruct another implementation agent's reasoning or a moving boundary.

**Handoff approach:** preserve existing reviews without repeatedly updating or redoing them during structural migration. Record the components affected by a boundary change here; after their applicable migration prerequisites are stable, assess each existing review once against the resulting contract and update or redo only what is needed. Functional completion remains subsequent component work unless it blocks a structural acceptance criterion.

## 5. M1 notification and case boundaries

{read: NOTIFICATION_INTERACTION_CONTRACT.md; ../../app/guestbook/notification_delivery.py; ../../app/notifications/service.py} Lifecycle supplies visibility and moderation content; composition coordinates delivery completion and owner-supplied recipient facts. An import check prevents notification service imports of foreign domain implementations, but physical references, transaction contracts and deletion races still need work. Guarded service-case and moderation-record deletion tests do not establish safety of unguarded Django collector deletion.

{read: NOTIFICATION_INTERACTION_CONTRACT.md#transactions-ownership-and-failure} The owner-deletion handoff now states the lock and recheck required before a future case or moderation-record deletion. A bounded production-code search found no such direct deletion to patch; guarded tests do not establish unrestricted collector safety. Notification, back-office and lifecycle reviews must account for this boundary at their stable handoffs.

{read: ../../app/accounts/submission_views.py; ../../app/core/operations.py} The private-only edit precondition and its transaction now belong to a named lifecycle operation instead of the HTTP adapter. The general edit operation is unchanged. Lifecycle and account/submission reviews are affected and will be checked at their stable handoffs.

{read: ../../app/accounts/retention.py; ../../app/core/operations.py} Lifecycle supplies due parental-expiry candidate IDs and normalizes a disappeared testimony to a refusal; the scheduler no longer traverses lifecycle tables. The locked recheck and existing per-request outcomes remain. Lifecycle and retention/account reviews are affected and will be checked at their stable handoffs.

{read: ../../app/core/domain.py; ../../app/core/operations.py; ../../docs/specs/data-model/Testimony.md} The edit-time baseline and hiding decision is now a pure lifecycle decision with adapter agreement checks. Existing behavior permits `until-approved` hiding for a submitted testimony with no baseline, contrary to the specification's submitted-state table. The extraction preserves and explicitly tests that discrepancy; it must be corrected as lifecycle component work, not treated as specification compliance or an accepted risk. Other lifecycle decisions and M4 coordination remain unfinished.

{read: ../../app/core/domain.py; ../../app/core/operations.py; ../../app/core/tests/test_publication.py} Edit supersession decisions now determine which private candidate and old parental request to retire, and whether a replacement needs parental confirmation. The adapter retains the existing locked standing-authorization lookup; its independent correctness and the complete lifecycle core remain unproven.

{read: ../../app/core/operations.py; ../../docs/specs/data-model/Testimony.md#contributor-hiding} The current contributor-hiding operation refuses changes while a hold or protection is active; the specification permits clearing contributor hiding without overriding a hold. Investigate and reconcile that mismatch during lifecycle completion. A bounded source search found no production caller, so extracting the incomplete operation is not a prerequisite for unrelated structural work.

{read: ../../docs/specs/back-office.md#intake; ../architecture/components-and-contracts.md; ../../app/core/operations.py} First-submission intake control is not implemented. The specification defines a daily limit and manual pause, but the inspected requirements do not define the daily window or time zone; the architecture's counter and lock are a proposal, not an accepted mechanism. Settle the applicable handoff before independent submission completion; it does not block unrelated structural work.

{read: ../../app/backoffice/cases.py; ../../app/core/moderation.py; ../../app/backoffice/workbench.py} Case registration passes an integer case ID through lifecycle to the workbench, rather than exposing the back-office model instance. The back-office and lifecycle/moderation reviews depend on this handoff; check their applicability at their stable handoffs, as described in item 4.

{read: APP_RECONCILIATION.md#semantic-ownership-and-complete-dependencies; ../../app/core/tests/test_moderation.py} The appeal-case handoff states its transaction, testimony-lock and rollback requirements. Two-connection tests exercise both orderings against the current prototype, which serializes through the shared gate; they do not prove the independent testimony-lock protocol or an M4 gate replacement. The scheduled ordinary-refusal prototype is not the approved launch policy.

{read: ../../app/backoffice/templates/backoffice/notifications.html; ../../docs/specs/data-model/OutboxMessage.md} Partial manual retry and failure evidence were implemented while working on the seam. Preserve them, but do not require complete notification workflows, independent monitoring, or the fifth-failure rule before advancing unrelated structural work. Those remain unfinished requirements, not accepted risks. The [notification contract](NOTIFICATION_INTERACTION_CONTRACT.md) records the remaining limits.

{verified: uv run --locked --env-file .env pytest -x --tb=short -q --disable-warnings} The last full test run reported 389 passed. It did not prove the missing concurrency protocol, release readiness, deployed role permissions, or a safe migration of the existing database.

## 6. M1 dependency: exact publication-protection clearing

{read: ../components/protection-coordination.md; ../../docs/memory/component-ownership-baseline.md; ../../app/core/protection.py} Lifecycle owns publication-protection identities and supplies set and query operations. Exact-source clearing is not implemented. The [exact-source clearing contract](../components/protection-coordination.md#m1-contract-exact-protection-clearing) states the intended ownership, stale-target, transaction and journal-lift boundaries; no clear operation is implemented.

{inferred: M1 and M4 acceptance criteria in APP_RECONCILIATION.md (read)} This contract belongs to M1 because the approved ownership direction needs an actionable cross-owner boundary. Next, complete the remaining M1 dependency and transaction contracts before lifecycle extraction. Durable journal implementation, recovery, global gate replacement and their concurrency proof belong to M4. Do not add a public action, automatic recovery, a new risk guarantee, or an existing-database migration as part of this contract. The [protection coordination findings](../components/protection-coordination.md) record the current cutover and its rollout limits.

{read: ../../docs/specs/launch-risk-frontier.md; ../../docs/decisions/0038-defer-irreversible-moderation-effects.md} The accepted launch decisions remain in force. The prototype still schedules ordinary refusal contrary to the current decision; prompt erasure, review after erasure and truthful messages remain a separate coordinated functional task. The never-published recovery staging built during this work is preserved, but is not a prerequisite for describing the M1 clearing contract.

## 7. Current coordination boundary: parental rate-limit serialization

{read: ../../app/accounts/rate_limits.py; ../../docs/specs/concurrency.md; ../components/migration-inventory.md} Parental rate limiting uses advisory locks prohibited by the concurrency specification. Test a transient unique-row lock in the existing transaction, retaining the rolling window, daily keyed digests and rollback behavior without persistent lock rows or cleanup. A schema migration and quiesced old/new writer cutover are required; the configured database's disputed migration history remains a separate rollout blocker and must not be modified. This does not resolve other advisory-lock users or the edition gate. Account and lifecycle reviews remain deferred until their boundaries are stable.

{verified: uv run --locked --env-file .env python app/manage.py makemigrations accounts --settings guestbook.settings_test} Migration generation stopped with `InconsistentMigrationHistory` on the configured database: `reports.0001_initial` is recorded without its current dependency `core.0018_same_testimony_references`. No migration or database modification was performed, and the transient-lock protocol has not been tested or implemented. A separate unresolved protocol question is lock ordering when one outer transaction invokes parental limits for different parents. Resume only after the migration-history blocker is resolved or the owner authorizes a suitable isolated migration-generation environment; do not reset or fake the existing history.
