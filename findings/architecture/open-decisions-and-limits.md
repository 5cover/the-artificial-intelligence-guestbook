# Open decisions, specification defects and limits

Status: the owner's review of this study on 2026-12-30 settled most items. Each item below records its outcome. Items still open name what they block.

## Specification defects

S1. Scheduled removal of a published testimony was not representable. Resolved: [ModerationRecord](../../docs/specs/data-model/ModerationRecord.md) no longer has a separate constraint for decision sets. The presence rule stays in the presence matrix, and the decision set is stated once in the deferred-effects paragraph: `remove` applies to a published testimony, and `refuse` and `unreviewable` to a never-published submission. The "never-published" qualifier had been added by the commit that introduced `unreviewable` and scoped `remove` by mistake.

S2. "Exactly one" was not enforced by a unique index. Resolved: [data model](../../docs/specs/data-model.md) now says a unique index gives at most one, and that a rule of the form "exactly one" names a separate mechanism for the other half.

S3. Deletion order was stated in several places. Resolved: the order is written once as the [erase order](../../docs/specs/deletion-lifecycle.md#erase-order), and the data-model pages refer to it. One question remains open: a purge record keeps its revision rows until it is deleted (see the open question in the deletion lifecycle).

S4. The job runner. Not changed. [Retention](../../docs/specs/retention.md#scheduled-jobs) is the current decision (a systemd timer and a management command). [ADR 0010](../../docs/decisions/0010-stack-django-postgresql.md) is historical and was not edited.

S5. The project's index points to `ARCHITECTURE.md`, which the owner removed and then restored. Not changed by this study.

S6. Account closure. Resolved: account row deletion is the final phase of the withdrawal procedure, in both the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#testimony-withdrawal-procedure) and the [Account](../../docs/specs/data-model/Account.md) page.

S7. Revision numbers are outside the journal's high-water mark. The [revision](../../docs/specs/data-model/Revision.md) page says a revision number is never reused, but the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups) records only the public-ID high-water mark. A restore to a database that ends at revision 2 could issue a different revision 3 after readers had cited the first one. Proposal: record the greatest revision number exposed in the same journal state. The owner must decide, because this changes the journal contents.

## Corrections to the earlier findings

C1. The parental address after early confirmation is already decided by [ADR 0042](../../docs/decisions/0042-parallel-parental-confirmation.md), rule 2. The open part is the assurance review under its rule 8, which does not block the design. The earlier system design assessment was removed from the repository; its history remains in Git.

C2. Effects of a failed operation. [ADR 0039](../../docs/decisions/0039-staged-back-office-work.md) already records that a multi-system operation can leave protective or uncertain external effects. Resolved: the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#effects-the-project-cannot-undo) records each effect the project cannot undo with its result, and warns the custodian when the effect was not intended, was repeated beyond its limit, or has an unknown result. A recorded success does not stand in for an unexpected effect.

C3. Ambiguous recovery. Resolved in the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups): an uncertain effect of an idempotent instruction is repeated on replay, and investigation is reserved for questions of authorization and scope, or for a non-idempotent instruction with an unknown outcome. [ADR 0022](../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md) item 3 states the same rule.

C4. [docs/ARCHITECTURE.md](../../docs/ARCHITECTURE.md) conflicts with the [concurrency spec](../../docs/specs/concurrency.md) in three places. Its lines 73 and 125 place the edition gate before the account and testimony locks. Its line 195 makes the gate a shared lock, where the spec takes the gate row. Its line 151 leaves a crashed send for the custodian, where [ADR 0045](../../docs/decisions/0045-at-least-once-transactional-mail.md) and the spec reclaim the lease and accept a duplicate. The specification governs. The document needs correction. This study does not edit it.

## Decisions

D1. Caching of public responses. Resolved by [ADR 0044](../../docs/decisions/0044-no-shared-cache-and-per-request-downloads.md): no shared cache serves testimony pages, data responses or edition packages until a cache design with a verified, fail-closed purge is accepted. The [threat model](../../docs/specs/threat-model.md#availability-and-abuse-at-scale) is updated.

D2. Per-request download gate. Resolved by ADR 0044: the application checks the edition's current state on each package request before any byte is sent, and the response is `no-store`. The [identifiers](../../docs/specs/identifiers.md#data-urls) page is updated.

D3. Recovery of ambiguous instructions. Resolved in the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups): the journal holds a versioned state, which restore replays idempotently. Additions are written before their commit and removals after it, so a failed commit cannot lift a restriction. Open: whether the backup provider supports object lock and complete listings (deletion lifecycle, open question 2). Neither is verified.

D4. Stored baseline or derived selection. Resolved as "keep the stored baseline" (see T4). The question of whether a derived selection would select the same revision in every restoration history remains a possible future check.

D5. Notification delivery. Resolved by [ADR 0045](../../docs/decisions/0045-at-least-once-transactional-mail.md): delivery is at least once, and duplicates are accepted.

D6. Testing tools. Resolved: `hypothesis` (property-based and stateful testing) and `import-linter` (import boundaries) are added as development dependencies, with the research in [test tools for protocols](../../docs/research/2026-12-30-test-tools-for-protocols.md). No contracts or stateful tests are written yet.

D7. Formal modelling of the withdrawal and journal protocol. Not justified for the first release unless D3 changes or the restore drill fails. Trigger: either of those.

## Trade-offs

T1. One core versus several small components. Chosen: one core, because the two-gate rule must stay in one place.

T2. A pure core with an adapter versus model logic inside the ORM. Chosen: pure core, checked against the adapter by model-based tests, recorded in [ADR 0046](../../docs/decisions/0046-pure-lifecycle-core.md).

T3. An outbox and a journal versus a single database. Chosen: both, kept minimal. The outbox is specified in [OutboxMessage](../../docs/specs/data-model/OutboxMessage.md).

T4. Derived versus stored selection. Chosen: stored, until D4's ordering proof exists. No change, per the owner's review.

T5. A per-request download gate versus static file serving. Chosen: the gate (ADR 0044).

T6. Caching versus immediate hiding. Chosen: immediate hiding, with no shared cache (ADR 0044).

T7. Stored parental address versus asking again. Chosen by ADR 0042: ask again, and do not keep the address. Under review through its assurance review.

T8. Lifecycle as a single tall component versus a fast team. Chosen: one tall component. Parallelism comes from the satellites.

## Limits

- The study did not read the prototype under `app/`, as the brief requires. It did not read `docs/ARCHITECTURE.md` in its first pass. The comparison with it, recorded in C4, and the corrections to the lock order and intake were made afterwards.
- No code was run, no experiment was repeated, and no benchmark was made. Statements about difficulty are judgments from the specifications.
- The earlier restore experiment in `ignore/` was not re-run.
- Nothing here is legal analysis. Statements about GDPR, the DSA or the LCEN are taken from the project's own specifications.
- The study does not verify external services: hosting controls, mirrors, mail providers and search engines.
- The lock order is the one in the [concurrency spec](../../docs/specs/concurrency.md#lock-order), which is binding. The phase lists, the intake counter location and the revision floor (S7) are proposals for the owner to accept. They are not yet decisions.
- AGENTS.md asks for tables with leading and trailing pipes, while the mdlint configuration in `pyproject.toml` (MD055) requires the form without them. The lint configuration is what the repository enforces, so AGENTS.md is stale on this point.
