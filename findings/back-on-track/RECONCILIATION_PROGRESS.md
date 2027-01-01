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

{read: findings/components/typed-recovery-log.md; findings/back-on-track/APP_RECONCILIATION.md} The implementation is still partial. The [typed recovery log assessment](../components/typed-recovery-log.md) describes its limits.

**Why this matters:** recovery must prevent a restored backup from silently undoing known erasures or protections, within the losses and operational burden you explicitly accepted.

## 4. Second and third requested steps: stabilize, then review components

{read: findings/components/rendering-contract.md; findings/components/archive-records-contract.md; git history} I carried out component reviews, fixes, and provisional freezes while migration work was still incomplete. For example, rendering and offline archive-record contracts were provisionally frozen (`9445dee`, `085be07`); archive and bag-builder defects were subsequently fixed, including `a7f1ccb` and `ba164e7`.

{inferred: your requested sequence, the plan's parallel-work provisions, and the cited commits, all read} This needs a careful distinction: the **migration plan allowed** some independent offline work in parallel, but I did not keep your overarching sequence clear or demonstrate that each review used a stable applicable contract. Those reviews and fixes are preserved, not discarded. They may need to be revisited where migration changes their contracts, dependencies or assumptions.

**Why the sequence matters:** once the structural baseline is stable, an independent reviewer can judge one component against a known contract without having to reconstruct another implementation agent's reasoning or a moving boundary.

## 5. Most recent work: publication coordination and notifications

{read: findings/components/edition-gate-lock-order.md; app/notifications/service.py} The latest structural investigation found that a shared edition gate is used by publication, withdrawal, capture, recovery and reads. Reordering just one path could deadlock against paths that retain the old order; the [lock-order inventory](../components/edition-gate-lock-order.md) records the dependencies. It is an inventory, **not a proven replacement protocol**.

I then proposed moving a visibility calculation out of notifications. That is relevant to M1, but I proposed the code change before establishing its complete transaction and failure contract. You correctly asked me to stop and restore the context.

{verified: uv run --locked --env-file .env pytest -x --tb=short -q --disable-warnings} The last full test run reported 337 passed; it did not prove the missing concurrency protocol, release readiness, or a safe migration of the existing database.

## Immediate next bounded piece

**State: launch decisions propagated through this stack and its affected architectural guidance.** The [launch risk frontier](../../docs/specs/launch-risk-frontier.md) records accepted recovery, notification, ordinary refusal and other launch risks. Individual back-office actions replace session-wide staging; direct parental confirmation precedes moderation when required; initial collection does not require the hosted-edition path. Two project-controlled edition copies remain the target. These choices do not require a general automatic recovery engine or scheduled mail sender. The [reconciliation plan](APP_RECONCILIATION.md), [component architecture](../architecture/components-and-contracts.md) and affected assessments now distinguish current requirements from prototype behavior and superseded recommendations.

**Current M1 piece: notification interaction.** Post-commit notification attempts are in place. Lifecycle supplies decision-time visibility from its eligibility view, shared with the public-read view, and contributor-facing moderation content to notifications. Focused tests cover agreement and rollback; the later pure lifecycle rule and deployed reader permissions remain unverified. A composition-supplied completion callback coordinates lifecycle and notification writes in one transaction; notifications no longer directly reads or writes moderation records for delivery. Parental-expiry orchestration also lives in composition, with the retention job receiving that operation explicitly. Account addresses and report facts are read at send time through owner queries supplied by composition; enqueue receives identifiers and decision-time facts. The outbox retains physical foreign keys. Recipient kind and withholding reasons are explicit, with lifecycle completion recording unavailable versus withheld evidence; historical failed and uncertain states are preserved without inventing their causes. The [outbox model](../../docs/specs/data-model/OutboxMessage.md) includes report contacts and configured custodian alerts in the same delivery mechanism; the prototype does not implement its complete failure and recipient rules. Pending or uncertain outcomes need usable custodian handling and independent monitoring. The immediate urgent-alert requirement remains, with operational testing and review of applicable notice obligations before launch. The nonbinding [notification interaction contract](NOTIFICATION_INTERACTION_CONTRACT.md) describes the handoff and remaining visibility conformance, completion evidence, known-failure accounting, coordinated lock ordering and existing-data handling.

**Cross-cutting launch-policy mismatch:** the prototype still schedules ordinary refusal, and the moderation statement templates describe that schedule. Correcting only the template would misdescribe the current refusal operation; align the operation, recovery evidence, post-erasure review and messages together after their migration prerequisites are settled. The queue, detail view and locked approval, return and refusal now require direct or standing parental authorization. Confirmation no longer publishes a legacy preapproved candidate; such candidates remain private and need explicit reconciliation. The binding requirements are in [ADR 0038](../../docs/decisions/0038-defer-irreversible-moderation-effects.md) and [ADR 0042](../../docs/decisions/0042-parallel-parental-confirmation.md).

{inferred: M1 criteria in the reconciliation plan and the approved ownership baseline, both read} **Next: resolve the remaining notification interaction contract.** The callback wiring is a partial seam, not completion of M1: the future pure visibility rule, full delivery states and monitoring, dependency cleanup and the cross-component lock protocol remain. In particular, any future moderation-record deletion must lock that record before Django clears its outbox references; the implemented guarded-order tests do not prove safety of unguarded deletion. Do not infer a new guarantee from an accepted risk.

It belongs here because the ownership _direction_ is approved, but the plan requires a usable transaction contract before the dependent implementation can be judged safe. This piece does **not** implement leases, change the recovery log, resolve the edition-gate protocol, freeze a component, or constitute a component review. The hosted-edition release path remains a separate later gate, not a prerequisite for initial collection or this notification contract.

{unverified} I cannot reconstruct every decision made during the long session from the current context. The status above is grounded in the cited repository files, commits and your recorded instructions; it is not a comprehensive audit of every commit against every plan criterion.

## 6. M1 dependency: lifecycle-owned publication protection

{read: ../components/protection-coordination.md; ../../docs/memory/component-ownership-baseline.md} The coordinated local cutover introduces lifecycle-owned protection identities, backfills blocked requests, and switches the public view and eligibility readers together. The existing edition gate and the request's own workflow milestone remain. Parental-editions-only restrictions and recovery's manual hiding remain separate protections. The cutover is not a gate-order fix or a completed recovery protocol.

{verified: disposable PostgreSQL migration rehearsal} A synthetic forward migration backfilled blocked requests while leaving nonblocked and account-only requests without testimony unprotected. The local tests cover separate identities, rollback and both orderings against moderation under the existing gate. No protection-clearing operation is supplied yet; future clearing must identify its exact source and satisfy the journal's after-commit rule. Do not apply these migrations to the configured existing database until its history and data provenance have been investigated on a protected copy. A real rollout requires quiescing old writers or a proven compatible cutover.

{read: ../../app/core/migrations/0021_publication_eligibility.py; ../../docs/procedures/configure-database-roles.md} The shared eligibility view is private and the existing public view keeps its public columns. Decision writers need access to the private view; the public reader must not receive it. A synthetic forward and reverse migration exercises the seam, not the configured database or deployed role grants. Malformed authorship disclosures are excluded from listings and search as well as detail pages.
