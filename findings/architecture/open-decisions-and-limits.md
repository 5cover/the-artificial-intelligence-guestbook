# Open decisions, specification defects and limits

## Specification defects

These are verified against the current text. The study does not change them.

S1. Scheduled removal of a published testimony is not representable. [ModerationRecord](../../docs/specs/data-model/ModerationRecord.md) constraint 1 allows `effect_due_at` only for `refuse`, `remove` and `unreviewable` "on a never-published submission". The deferred-effects section repeats that limit. The same file's state-behavior rule says that "while a remove is scheduled, the testimony is hidden in awaiting-edit", which describes a published testimony. [Testimony](../../docs/specs/data-model/Testimony.md#state-transitions) says a scheduled removal first hides a published testimony. [ADR 0038](../../docs/decisions/0038-defer-irreversible-moderation-effects.md) and the [moderation procedure](../../docs/procedures/moderate-testimonies.md) both describe deferred removal of published testimony. The record cannot store the case the other documents require. Recommendation: allow scheduled `remove` for a published testimony in constraint 1 and in the deferred-effects sentence, because the other documents already rely on it. This is a decision for the owner, since it changes a constraint.

S2. "Exactly one" is not enforced by a unique index. [Data model constraint 2](../../docs/specs/data-model.md#constraints) says that "exactly one current revision" is enforced by unique or partial unique indexes. A unique index allows at most one. Requiring exactly one needs a deferred constraint, a domain check, or a state representation that makes absence impossible. Recommendation: correct the wording and name the mechanism for each "exactly one" rule.

S3. Deletion order is stated in three places. [Revision](../../docs/specs/data-model/Revision.md) says delete revision rows first, [ConsentRecord](../../docs/specs/data-model/ConsentRecord.md) says delete consent records first, and [ModerationRecord](../../docs/specs/data-model/ModerationRecord.md) says clear moderation links before deleting. These are compatible as written, but they describe an order that an implementation must compute. Recommendation: one erase plan, specified once.

S4. The job runner is decided in one place and open in another. [Retention](../../docs/specs/retention.md#scheduled-jobs) specifies a systemd timer and a management command. [ADR 0010](../../docs/decisions/0010-stack-django-postgresql.md) still lists the job runner among the choices to be made. The retention entry should be taken as the decision, and ADR 0010 should be updated when the owner accepts it.

S5. The project's own documentation index points to a file that has been removed. `docs/README.md` links to `ARCHITECTURE.md`, which the owner has removed from the working tree while redesigning. The owner has said it will be restored after this work, and the link is left as it is.

S6. Account closure is described as one operation and as an ordered procedure. [Account](../../docs/specs/data-model/Account.md) says closure withdraws the testimony, writes the identification record and deletes the account row "in the same operation". The [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#testimony-withdrawal-procedure) orders withdrawal first and then closure. Recommendation: make account row deletion the final phase of the withdrawal procedure, as [components and contracts](components-and-contracts.md) assumes.

## Corrections to the earlier findings

C1. The parental address after early confirmation is already decided. The earlier [system design assessment](../SYSTEM_DESIGN_ASSESSMENT.md) treats it as unresolved. [ADR 0042](../../docs/decisions/0042-parallel-parental-confirmation.md) rule 2 says that if the request has been deleted, the contributor is asked for the address again, and the record is not kept to compare. The open part is the assurance review that ADR 0042 rule 8 asks for before launch. It does not block the design.

C2. The stated effect of a failed operation has been amended. The earlier assessment and the [workflow stages note](../WORKFLOW_STAGES_AND_EFFECTS.md) say that ADR 0039 promises a failed operation changes nothing. The current [ADR 0039](../../docs/decisions/0039-staged-back-office-work.md) consequences say that a multi-system operation can leave protective or uncertain external effects. The remaining question is the wording of the withdrawal's protective steps, not the general rule.

C3. Ambiguous recovery is already specified as investigation. The earlier findings ask whether a durable instruction written before a commit authorizes completion after a restore. The [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups) already says an uncertain effect is investigated and not repeated automatically. The open question is how the investigation is informed, see D3.

## Decisions for the owner

D1. Caching of public responses. The [threat model](../../docs/specs/threat-model.md#availability-and-abuse-at-scale) says public pages are cacheable and served by the reverse proxy. The [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#testimony-withdrawal-procedure) requires invalidation and blocks output if invalidation fails, and the [identifiers](../../docs/specs/identifiers.md#data-urls) forbid stale responses for packages. No mechanism is specified for purging a reverse-proxy cache. Blocks: the deployment design of public-read. Options: no shared caching of testimony pages; short lifetimes; or purge with a verified fail-closed state. Recommendation: no shared caching for testimony pages until a purge mechanism is specified and tested.

D2. Per-request download gate. A package must not be served once disabled or superseded. The mechanism that checks state on each download is not specified. Blocks: the release design of editions and the first step of withdrawal. Recommendation: the application checks the gate on every download, and the proxy serves the bytes only after that check, so a disabled package is refused on the next request.

D3. Recovery of ambiguous instructions. Current rule: investigate, do not repeat. Proposal: write each database instruction with a precondition (expected state before) and a postcondition (expected state after). On replay, compare the restored database with the two states. If the postcondition holds, mark the instruction complete. If the precondition holds, apply it. Otherwise, stop for investigation. This removes the ambiguity for database effects without a commit marker outside the database. It does not cover hosting or mail. Blocks: the journal format. Recommendation: adopt it as an addition to the current rule, with manual investigation kept for every other case. It needs a crash test before adoption.

D4. Stored baseline or derived selection. The stored `archived_revision` is kept until every permitted restoration history is shown to select the same revision as the highest approved sequence. The restore question in the earlier database note remains open. Recommendation: keep the stored baseline.

D5. Notification delivery. Delivery is at least once. A crash after the provider accepts a message and before the status is saved can send a duplicate. Recommendation: accept this and record it, unless the provider supports idempotency keys. Verify that before relying on them.

D6. Testing dependencies. Property-based stateful testing, model-based testing and an import-boundary checker are not current dependencies. Adding them changes `pyproject.toml`. Recommendation: add them, after checking the package names and versions, which this study has not done.

D7. Formal modelling of the withdrawal and journal protocol. A formal model, such as one in TLA+, is not justified for the first release unless D3 changes or the restore drill fails. Trigger: either of those.

## Trade-offs

T1. One core versus several small components. One core keeps the two-gate rule in one place and costs size and review effort. Several components duplicate the rule and create races. Chosen: one core.

T2. A pure core with an adapter versus model logic inside the ORM. The pure core costs a second representation and a comparison test. It is the only oracle that can check the adapter, and the project's convention requires business rules outside the ORM. Chosen: pure core.

T3. An outbox and a journal versus a single database. Both add a table and a restore procedure. Without them, email and recovery are either lost or ambiguous. Chosen: both, kept minimal.

T4. Derived versus stored selection. Derivation removes a synchronization point but depends on an ordering proof not yet made (D4). Chosen: stored for now.

T5. A per-request download gate versus static file serving. The gate adds a database read to each download and makes a disabled package unavailable at the next request. Static serving is cheaper and cannot be revoked. Chosen, subject to D2: the gate.

T6. Caching versus immediate hiding. Caching reduces load. It conflicts with immediate hiding unless invalidation is verified (D1).

T7. Stored parental address versus asking again. ADR 0042 chose to ask again and not keep the address. This trades assurance for privacy. The trade-off is settled and under review, see C1.

T8. Lifecycle as a single tall component versus a fast team. The core is serial. Parallelism comes from the satellites.

## Limits

- The study did not read the prototype under `app/`, as the brief requires, and did not read `docs/ARCHITECTURE.md`, which the owner removed.
- No code was run, no experiment was repeated, and no benchmark was made. Statements about difficulty are judgments from the specifications.
- The earlier restore experiment in `ignore/` was not re-run.
- Nothing here is legal analysis. Statements about GDPR, the DSA or the LCEN are taken from the project's own specifications.
- The study does not verify external services: hosting controls, mirrors, mail providers and search engines.
- The lock order and the phase lists are proposals for the owner to accept. They are not yet decisions.
- One observation about the project's own conventions: [AGENTS.md](../../AGENTS.md) asks for tables with leading and trailing pipes, while the existing specifications and the lint configuration use the form without them. The study followed the existing documents, which pass the lint configuration. AGENTS.md should be reconciled with the actual practice.
