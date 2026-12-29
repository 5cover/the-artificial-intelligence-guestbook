# Database integrity from typed records

Date: 2026-12-29

{read: ../docs/specs/data-model.md; ../docs/specs/deletion-lifecycle.md; ../docs/specs/archive-format.md; ../docs/decisions/0006-archive-first-replaceable-application.md} This is an owner-requested, nonbinding investigation of the operational representation. The archive and its contracts remain independent of the database. Existing specifications govern until changed; the examples below do not change product behavior or prescribe a migration. This analysis reads the specifications, not the prototype, and does not establish a complete schema.

## Starting point: one collection of typed records

{read: owner's clarification of the typed-record thought experiment} Imagine a JSON Lines-like collection of flat records. Each record has a type field and other fields at the same level; the fields that apply depend on its type. There is no nested JSON document containing the record's data. For example, these illustrative records represent a testimony and a revision:

```jsonl
{"type":"testimony","id":1,"state":"submitted"}
{"type":"revision","id":2,"testimony_id":1,"sequence":1,"state":"pending"}
```

{inferred: owner's flat-record clarification (read)} As a relational thought experiment, one wide table could hold the union of those fields in ordinary columns, with a type discriminator indicating which fields apply. JSON Lines is an analogy for the record shape, not a proposal to store a JSON document in each row. A testimony and its revision are already distinct rows, so their relationship is already cross-row before any table is split.

```mermaid
classDiagram
    class Record {
        id
        type
        testimony_id
        sequence
        state
        other flat fields
    }
```

{inferred: the flat-record representation above (inferred); data-model type and retention rules (read)} This design has real advantages: individual records can be read, updated and deleted independently; shared columns retain ordinary SQL types; and checks, indexes and foreign keys can still be defined. A type-conditioned check can require a revision's sequence while requiring it to be absent on unrelated types. A generic ID reference alone does not prove the target has the required type, but a carefully designed composite foreign key can do more. The cost is that one wide table must express applicable columns, type-specific required and forbidden fields, and type-specific relationships and uniqueness across its variants. How much this costs depends on the exact design; one table does not make enforcement impossible.

{inferred: ../docs/specs/data-model.md#field-classification; ../docs/specs/retention.md; ../docs/specs/deletion-lifecycle.md (read)} It also makes access and retention boundaries less direct: a single generic table can mix public candidates, private email, evidence and operational records. A shared table does not make all of its values public, and separate tables are not sufficient security by themselves. The concern is the effort to make permissions, expiry and deletion inspectable, not a claim that one table prevents them. Transaction and contention costs depend on actual operations, not table count. This study has no performance measurements.

## How to decide a split

{inferred: typed-record baseline (inferred); ../AGENTS.md#causal-simplicity-and-proportionality (read)} Start with the record types and their required behavior. Split or group them only for a named benefit: independently enforceable identity or references, different access, retention or deletion, repeatable records with their own lifecycle, or a separately frozen or recovered artifact. For every split, state the new cross-record rules and how they are enforced. A new table is not automatically safer, and a cross-row invariant is not automatically a design failure.

{read: ../docs/specs/data-model.md#constraints; PostgreSQL 18 constraint documentation} PostgreSQL declarative constraints can enforce required values, row-local checks, uniqueness and foreign keys, including composite references. A unique or partial unique index establishes at most one matching row, not existence. A `CHECK` is not a reliable cross-table assertion, and a check evaluating to null passes. Transactions make database changes atomic; they do not themselves decide authorization, prevent every concurrency race, or commit external effects. See [PostgreSQL 18 constraints](https://www.postgresql.org/docs/18/ddl-constraints.html).

## Incremental reconstruction

{inferred: the cited specifications (read); alternatives in this section (inferred)} The following sequence is a reasoning device, not a proposed migration order. More than one physical schema can satisfy the same requirements; the recommendations are provisional until the lifecycle probes below pass.

Step|Pressure and smallest useful separation|Benefit|What remains or is added
-|-|-|-
Account and sign-in|Account and sign-in tokens have private access and lifetimes distinct from testimony content. Consider separate relations with type-specific columns and constraints. [Account](../docs/specs/data-model/Account.md), [SignInToken](../docs/specs/data-model/SignInToken.md)|The applicable columns and reference targets become explicit in the relation; type-conditioned constraints in the wide table may no longer be needed.|The account-to-testimony link and one-testimony-per-account rule already cross records in the starting point; they still need a foreign key and uniqueness for present links. Separate rows in the wide table already allow individual expiry and deletion.
Restricted identification|Retained identification records must not link to active accounts, testimonies or revisions and have restricted use and their own clocks. [IdentificationRecord](../docs/specs/data-model/IdentificationRecord.md)|A distinct storage and access boundary reflects the specified separation.|Its permitted access, timely erasure and retention across recovery are not guaranteed merely by choosing a table.
Testimony and revisions|Revisions are separately submitted and reviewed; their metadata can outlive their bodies. Consider separate relations for their different fields and constraints. [Testimony](../docs/specs/data-model/Testimony.md), [Revision](../docs/specs/data-model/Revision.md)|A revision-to-testimony foreign key and per-testimony sequence uniqueness express ownership and ordering with type-specific targets. One revision row can retain metadata while its body is cleared.|These were already separate records in the starting point; ownership and uniqueness could also be enforced there with suitable constraints. The selected approved revision and published-state guarantees cross records in either design. A foreign key does not prove approval, currentness or safety.
Parental request|A short-lived request contains the parent address and targets one exact revision. Consider its own relation. [ParentalRequest](../docs/specs/data-model/ParentalRequest.md)|Its columns, permissions and constraints can be considered separately; expiry can target the relation.|A separate typed row in the wide table also has an individual expiry and deletion. Confirmation, moderation and a competing edit need a coordinated operation in either representation. A reference does not prove a candidate remains current.
Consent evidence|Consent is recorded per submission and can outlive a revision reference after withdrawal. Consider a separate relation for its evidence fields and constraints. [ConsentRecord](../docs/specs/data-model/ConsentRecord.md)|Evidence-specific field and access rules can be expressed without conditioning unrelated record types.|A separate consent record in the wide table also has an independent lifetime. Publication still depends on the applicable consent path and confirmation of the exact first candidate where required.
Moderation and recovery work|Decisions, notices and cases have their own retention and follow-up. Consider relations for their different fields and access rules. [ModerationRecord](../docs/specs/data-model/ModerationRecord.md), [OperatorCase](../docs/specs/data-model/OperatorCase.md)|The applicable field and relationship constraints can be specific to each relation.|Typed rows can already record decisions and follow-up independently. An active hold must refer to the correct decision, and removing one restriction must not clear another. External effects need recoverable coordination.
Editions and recovery journal|Editions freeze selected content; the erase-on-restore journal is independent of database snapshots. [Archive format](../docs/specs/archive-format.md#building-and-validating), [deletion lifecycle](../docs/specs/deletion-lifecycle.md#backups)|Live edits cannot silently rewrite an edition; an independent journal can protect recovery from an older snapshot.|Database transactions alone cannot atomically establish external journal durability, hosted-file removal or mirror compliance.

{inferred: table above (inferred); ../docs/specs/data-model.md#conceptual-types (read)} Typed relations are a promising next representation, not a mandate for one table per domain noun. For example, identity and authorship are structured values of a revision and do not automatically need separate tables. A table boundary does not by itself enforce authorization or complete a retention procedure. Foreign keys should follow the specification's restrictive or nullifying deletion behavior; they do not replace the deletion lifecycle.

## Candidate shape

{inferred: incremental reconstruction above (inferred); referenced data-model files (read)} This diagram shows the core relationships to investigate. Classes are conceptual record types, not an agreed physical schema. Cardinalities show only the relationships in this slice: a consent record can retain evidence after its revision reference is cleared, and a testimony can lose its account link on withdrawal. The independent identification store and recovery journal are deliberately not linked to the active graph. Editions are frozen artifacts, not live joins to revision rows.

```mermaid
classDiagram
    Account "0..1" <-- "0..1" Testimony : account link
    Testimony "1" <-- "0..*" Revision : belongs to
    Testimony "1" <-- "0..*" ConsentRecord : evidence for
    Revision "0..1" <-- "0..1" ConsentRecord : candidate while retained
    Revision "1" <-- "0..1" ParentalRequest : exact candidate
    Testimony "0..1" <-- "0..*" ModerationRecord : concerns
    Testimony "0..1" <-- "0..*" WithdrawalRequest : active target
    class IdentificationRecord {
        restricted and unlinked
    }
    class Edition {
        frozen public artifact
    }
    class RecoveryJournal {
        independent of snapshots
    }
```

{inferred: ../docs/specs/data-model/Revision.md; ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/ParentalRequest.md (read)} Keep revision body and metadata together in the first schema candidate. A body may be cleared while metadata remains. Do not introduce separate candidate-content and approved-baseline tables merely to make a presence check local: compare that additional representation and its deletion and update paths against the actual invariants first. The starting point already has separate flat testimony and revision records; the question is what moving them to different relations gains over that starting point.

## Revision selection: three alternatives

{read: ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/Revision.md; ../docs/specs/data-model.md#public-read-boundary} The current model stores `public_revision` and `archived_revision`. In `published` they name the same approved revision; in `awaiting-edit` the public reference is absent and the archived reference may remain. Contributor hiding and legal holds independently block access. The public read view and restricted role are already specified; a view does not erase cached output or independently repair inconsistent base records.

Alternative|Benefit|Remaining issue
-|-|-
Derive the highest-sequence approved revision|No stored selection to synchronize; ownership follows from querying that testimony's revisions.|Must establish that every permitted restoration selects this revision. A published row's usable revision remains a cross-row invariant.
Store one baseline reference; derive public selection|Removes the duplicate public reference and permits a row check that `published` has a selection.|The selection must belong to the same testimony and be approved with retained content; the reference may duplicate a derivable fact.
Store both current references|Closest to the present conceptual model.|In `published` their required equality adds a redundant fact and a potential disagreement.

{inferred: the alternatives above (inferred); ../docs/specs/data-model/Revision.md; ../docs/specs/data-model/Testimony.md (read)} Prefer the derived query as the simplest candidate, not an accepted decision. Do not select the latest approved revision that happens to have a body: that could fall back to older content after a purge. Select by the agreed ordering first, then require retained content for public output. Approval before parental confirmation is not publication; a submitted testimony remains private. An approved revision can also be hidden before its first actual exposure, so `live_at` is not a general substitute for approval.

{inferred: restoration and body-retention rules in ../docs/specs/data-model/Testimony.md and ../docs/specs/data-model/Revision.md (read)} The open issue is whether an authorized restoration may select a retained older approved revision while a later approved revision exists. The specifications describe restoring a retained safe approved revision and normally remove superseded bodies, but this investigation has not proved that every hold, purge and restoration history makes highest sequence equivalent to the intended selection. If selection can differ, store one explicit selection or identify another authoritative fact; do not silently change restoration behavior.

### Walk the alternatives through the same histories

{inferred: ../docs/specs/data-model/Revision.md; ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/ParentalRequest.md (read); selection alternatives above (inferred)} Consider testimony T with revisions A and B, where A has the lower sequence. The comparison assumes the applicable operation enforces the required permissions and concurrency protocol; neither representation supplies those guarantees automatically.

History|Derived highest approved sequence|One stored baseline reference
-|-|-
A is public; B is pending or returned|Select A.|Reference remains A.
B is approved as the current edit|Select B after approval commits.|Approval changes the reference from A to B in the same transaction.
First candidate A is approved before parental confirmation|A is approved, but the testimony is submitted and the public view returns nothing.|The operation must not infer that a reference makes the testimony public; publication still waits for confirmation.
A is hidden or under a hold|Select A for authorized internal use; the public view blocks it.|Reference remains A; the public view blocks it.
Selected revision B's body is purged|Select B first, then return no content; do not fall back to A.|Clear or replace the reference as the applicable operation requires; `published` cannot retain an absent reference if a row check requires it.
A is explicitly restored while later approved B exists|The query still selects B. Whether this history is permitted is unresolved.|The reference can select A, but the domain must establish that A is retained, safe and authorized for restoration.

{inferred: the comparison above (inferred)} Both alternatives need transactional publication, stale-candidate protection, public eligibility and external deletion work. The stored reference makes the selection an explicit fact and supports a same-row published-presence check, but adds a write and consistency rules. The query removes that stored fact only if the selected revision always follows from sequence and review state. No result here establishes that a published testimony has a usable revision against unrestricted direct table writes.

## What protects the remaining invariants

Guarantee|Proposed authority|Limit and failure behavior
-|-|-
A revision belongs to a testimony; sequences are unique|Foreign key and composite unique constraint|Rejects an invalid write; does not decide which candidate to approve.
A published testimony has a usable approved revision|Named domain operations and a shared transaction and concurrency protocol|A direct base-table writer could bypass the rule. A public view must fail closed; an internal integrity check must surface the inconsistent state.
Parent confirms the exact current candidate|Operations bind confirmation and approval to the candidate and serialize competing edits|A foreign key alone does not establish currentness. Test both orderings and races.
Only eligible content and fields reach public reads|Restricted role and filtered public view, checked against domain eligibility|Does not invalidate files, caches or already distributed editions.
Erasure survives restore and propagates to controlled outputs|Recovery journal, database operation and recorded follow-up under the deletion procedure|Database commit cannot by itself prove an independent journal or external artifact changed. Keep restrictions on uncertain completion.

{inferred: ../docs/specs/data-model.md#constraints (read); alternatives and table above (inferred)} The current specification assigns cross-object rules to the domain and rejects triggers. This investigation suggests a narrower distinction: a composite foreign key can enforce a cross-object relationship without implementing a workflow. It also suggests the statement that unique indexes enforce "exactly one" needs qualification: they enforce at most one. These are findings for a future specification review, not changes to binding rules.

## Lifecycle probes before choosing a schema

{inferred: ../docs/specs/data-model/Revision.md; ../docs/specs/data-model/ParentalRequest.md; ../docs/specs/data-model/Testimony.md; ../docs/specs/deletion-lifecycle.md; ../docs/specs/archive-format.md (read)} Work each candidate representation through the same cases. A design is not accepted merely because its diagram is tidy.

Probe|Required result|Question for the representation
-|-|-
First approval and parent confirmation in either order|Publish only when both apply to the same current first candidate.|Can candidate identity and both gates be checked atomically without exposing an approved-but-unconfirmed submission?
New edit while an old review or parent link is open|The old review or confirmation must not authorize the new candidate.|What serializes the edit with confirmation and approval?
Approved baseline with pending or returned edit|Keep the prior safe approved version eligible unless an independent restriction applies.|Can selection ignore pending and returned edits without retaining unnecessary old bodies?
Hide, legal hold and ordinary moderation|Each restriction has its own authorized removal; one cannot clear another.|Do the query and write operations preserve restriction provenance?
Secret purge and restoration after a mistaken hide|Block unsafe content, purge affected retained payload, and restore only an authorized safe revision.|Can ordering alone determine the intended baseline, including when a hold preserves material?
Withdrawal and restore|Remove controlled content, preserve only required evidence and replay restrictions before reopening.|Which records persist, which references clear, and which actions cross the database boundary?
Edition build and later privacy correction|Freeze an eligible selection and correct the frozen artifact, not silently rebuild it from current data.|Where is the snapshot captured, and how is publication blocked after a later restriction?

{inferred: the probes and candidate shape above (inferred)} This document is a bounded design analysis, not a proof of minimum table count, an exhaustive invariant inventory, a PostgreSQL experiment, or a review of the prototype's implementation. The comparison identifies the decisive restoration condition but does not resolve it. A concrete schema and concurrency tests are still needed before treating either alternative as an implementation design.
