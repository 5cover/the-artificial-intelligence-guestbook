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

### Design for operations, not isolated constraints

{inferred: owner's write-set objective (read); ../docs/specs/data-model/Revision.md; ../docs/specs/data-model/Testimony.md (read)} A useful design goal is to make each domain operation expressible as a small, explicit set of validated changes to authoritative facts. Then derive consequences that are fully determined by those facts. The purpose is to remove independent synchronization obligations, not to minimize SQL statement count or claim that all business operations can be one database write. A **write set** is the set of persistent facts an operation changes. A transaction makes its included writes atomic; it cannot detect a necessary update that was never included.

{inferred: owner's clarification about database write interfaces (read)} A synchronization obligation can also be implemented by the database rather than by each application caller. A restricted function or a writable view with an appropriate trigger can perform a domain change and its dependent updates together. If every ordinary writer is required to use that interface, the application caller need not remember each update. That is a different guarantee from a bare foreign key and must be considered separately. This investigation asks how much of that procedural maintenance can instead be eliminated by the relations, declarative constraints and derivation; it does not rule procedures or triggers out as a matter of principle.

{inferred: owner's selection example (read); PostgreSQL 18 constraint documentation (read)} For example, a valid foreign key from a testimony to approved revision A does not prove that the reference was changed when revision B became the current approved revision. The reference can remain valid and stale. If the selection is completely determined by the authoritative revision facts, a read-time query removes that separate update and the resulting stale-reference state. A reference is not redundant if an authorized selection can differ from the query; that independent decision must be recorded somewhere.

{inferred: owner write-set objective (read); ../docs/specs/deletion-lifecycle.md; ../docs/specs/archive-format.md (read)} Compare designs by tracing each operation from its required preconditions through authoritative changes, derived consequences and required external effects. Identify which invalid outcomes are rejected, which updates could be omitted without rejection, and which races need locks or conditional writes. Keep essential evidence, publication identity, approved consent and frozen edition content even when removing them would reduce writes. Fewer statements, fields or tables are not objectives by themselves, and atomicity is not proof of validity. Do not retain unsafe content simply to make a value derivable.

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

{read: ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/Revision.md; ../docs/specs/data-model.md#public-read-boundary} Before the accepted simplification, the model specified both `public_revision` and `archived_revision` as references. In `published` they named the same approved revision; in `awaiting-edit` the public reference was absent and the archived reference could remain. The public reference is now derived from the archived reference and testimony state. Contributor hiding and legal holds independently block access. The public read view and restricted role are already specified; a view does not erase cached output or independently repair inconsistent base records.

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

### Compare the operation write sets

{inferred: ../docs/specs/data-model/Revision.md; ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/ParentalRequest.md; ../docs/specs/deletion-lifecycle.md (read); two selection alternatives above (inferred)} The following is a logical write-set comparison, not a count of SQL statements, an exhaustive implementation plan or evidence that either design has been tested. Candidate-specific consent and moderation records, first-exposure metadata, retention and follow-up are included when the relevant conditions hold. The reference column shows only the additional selection-related maintenance, not all writes. Both designs require the same domain behavior and authorization.

Operation|Authoritative changes that still matter|Extra selection maintenance with one stored baseline|With derived selection|If a required step is omitted
-|-|-|-|-
Submit an edit|Write a new candidate revision and its consent; create the specified identification record; replace or invalidate an earlier parental request where applicable; optionally set `until-approved` hiding.|Usually none: keep the previously approved baseline.|Query still finds the prior approved revision.|Missing consent or request invalidation can authorize the wrong candidate. A transaction does not notice an omitted write without a specific guard.
Approve a current edit|Record approval and moderation; clear only `until-approved` hiding; assign revision number and `live_at` on first actual exposure; clear superseded payload when required.|Install the approved revision as baseline in the same transaction.|The query selects the newly approved revision if highest approved sequence is the correct rule.|A forgotten reference update can leave the prior revision selected even though the foreign key remains valid. Derivation removes this particular omission, not a wrong approval, an exposure-metadata error or an unsafe retained body.
Complete first publication|After exact-candidate approval and parental confirmation where required, record first publication, allocate public ID and required metadata; coordinate the external ID high-water mark before exposure.|Install the approved revision as baseline as publication becomes effective.|The approved revision is selected from revision facts; testimony eligibility still changes independently.|Derivation does not set `published`, establish confirmation or make the external high-water mark durable. Missing any required gate must block publication.
Hide or lift a permitted hide|Record the contributor's hiding choice or its authorized removal; handle any first exposure metadata and invalidate public derivatives as applicable.|No reference update is needed if the baseline is independent of contributor hiding.|Public selection changes through the eligibility query.|A stale cache or hosted derivative can remain exposed even when the database view returns nothing; the view cannot invalidate it.
Moderate, purge or restore|Record the decision and applicable restriction; preserve or clear affected content under the hold, purge and retention rules; restore only an authorized safe revision.|Clear, retain or set the reference as the specific operation requires.|Recompute selection from authoritative revision facts; no fallback to older body. The restoration-order question remains open.|A valid but stale reference can select the wrong content. A derived query can also select the wrong content if its ordering does not express an independent restoration decision.
Withdraw|Block affected hosted outputs and prepare the independent replay instruction; record withdrawal and tombstone; erase or clear required content and links, retain prescribed evidence, and track follow-up.|Clear the baseline reference as part of the database changes.|Eligibility excludes withdrawn testimony; erase the same payload and links.|A hidden view does not erase content, update the journal or remove an edition. Omitted steps can leave recoverable or hosted copies.

{inferred: the operation table above (inferred)} Selection maintenance is only one part of these operations. Even a single SQL statement could omit a required evidence record or external effect, and several statements in one transaction can be necessary and correct. Compare the number of independent authoritative facts and unvalidated synchronization obligations, rather than reporting an unmeasured count of queries or claiming a minimum. A lock, conditional update, unique constraint or serializable transaction with appropriate retry may be needed to make the chosen operation safe against concurrent writers.

### How far do relations and derivation get us?

{inferred: ../docs/specs/data-model/Revision.md; ../docs/specs/data-model/ConsentRecord.md; ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model.md#public-read-boundary; ../docs/specs/deletion-lifecycle.md (read); PostgreSQL 18 constraint documentation (read)} This is a bounded assessment of representative rules, not a count of all project invariants. "Declarative" means enforced by keys, checks or other schema constraints; a derived query avoids storing its result but does not itself validate the underlying facts.

Rule or consequence|Relations and derivation without procedural database code|What remains|If a database write interface owns the operation
-|-|-|-
Revision ownership and sequence|Foreign key and per-testimony unique sequence reject nonexistent ownership and duplicate sequence; neither needs a synchronization write.|The operation still chooses the right candidate and allocates its sequence safely.|A function may encapsulate allocation, but is not needed for those two declarative constraints.
Baseline follows approved revision|If the correct baseline is always the highest-sequence approved revision, a query computes it without a stored reference or reference update.|Prove the ordering against restoration and purge. Approval, retention and published eligibility still need correct operations and concurrency control.|A function or trigger can instead maintain a stored reference and can centralize that maintenance; it must cover all relevant changes and be concurrency-safe.
Consent belongs to the revision's testimony|A composite foreign key can establish matching ownership when the nullable revision reference is present.|Existence of consent for every relevant candidate, the correct age path, and lifecycle clearing still need appropriate representation and operations.|A function can create evidence with submission and reject incomplete transitions; that procedural guarantee depends on its complete write boundary.
Public eligibility and attribution|A read-time view can derive eligibility and attribution from the authoritative state, restrictions and identity; no separate mutable eligibility or attribution value is required.|Base facts, authorization, first-exposure events and external derivatives still need their own guarantees. The restricted view role must not bypass the view.|A write interface can coordinate changes to base facts; it does not make previously generated files or caches disappear.
First parental publication|Foreign keys, uniqueness and row checks can protect parts of the exact-candidate evidence.|The two gates, current-candidate check, publication and races remain a coordinated transition in the proposed representations; declarative completeness has not been demonstrated.|A restricted function can own the transition for all ordinary callers, with tested locking and privileges. It does not prove that the provided actor identity or external action is trustworthy.
Withdrawal and recovery|The relational schema can protect references and retained evidence; the public view can stop returning withdrawn content.|Erasure, the independent journal, hosted editions, retries and ambiguous interruptions cross the database boundary.|A database function can own its database portion, but cannot by itself atomically complete the independent journal or external follow-up.

{read: PostgreSQL 18 CREATE VIEW and CREATE TRIGGER documentation} PostgreSQL can automatically update some simple views; more complex views are read-only by default and may use `INSTEAD OF` triggers to translate writes. That is not equivalent to a declarative invariant: the trigger is procedural code that must cover the intended actions and maintain valid outcomes. PostgreSQL's view `CHECK OPTION` has specific limitations for views with `INSTEAD OF` triggers. See [CREATE VIEW](https://www.postgresql.org/docs/18/sql-createview.html) and [CREATE TRIGGER](https://www.postgresql.org/docs/18/sql-createtrigger.html).

{inferred: owner's clarification (read); PostgreSQL 18 CREATE VIEW documentation (read); representative assessment above (inferred)} For a function or triggered view to be the ordinary write authority, callers must be unable to bypass it through base-table writes, and its behavior, concurrency and privileges must be verified. A privileged actor who can bypass or change that boundary is outside the guarantee. The function can eliminate the caller's separate reference update, but the dependent stored value and its maintenance still exist inside the database. Derivation eliminates that particular materialized dependency when it is semantically valid. Neither establishes that the entire domain operation has no remaining procedural work.

### Apply the same question to other values

{inferred: ../docs/specs/data-model.md#time; ../docs/specs/data-model.md#edition-periods; ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/PublicIdentity.md; ../docs/specs/archive-format.md#building-and-validating; ../docs/specs/deletion-lifecycle.md#backups (read)} For each stored value ask what operation changes its source and whether a second write exists only to reproduce a deterministic consequence. These examples are candidates for comparison, not approved changes to the conceptual model.

Value|Candidate authority and derivation|What to preserve or investigate
-|-|-
Public eligibility|Derive from testimony state, independent restrictions and the selected eligible revision in the specified public view.|The view and restricted role protect reads; actual visibility changes still require derivative invalidation and durable recovery restrictions.
Edition period|The model defines it from the UTC year of `received_at`.|Derivation could remove a synchronization obligation, but preserve the public/exported period and withdrawal's clearing rules. Compare query and indexing costs before changing representation.
Attribution|The model already derives it from the selected revision's identity mode and display name.|Keep anonymous and pseudonymous meanings distinct; do not retain a second mutable attribution string merely for convenience.
First public revision number and `live_at`|These record first actual exposure and are assigned then, not merely on approval.|They are historical facts, not safely derivable from current eligibility after later hiding or withdrawal. Keep the specified non-reuse and disclosure rules.
Consent, parental confirmation and moderation decisions|These record who or what was authorized or decided for a specific candidate.|Do not infer evidence from a current state or query result. Their separate retention and concurrency rules still apply.
Edition selection and rendered package|An edition freezes eligible content at a recorded snapshot; a privacy revision starts from that frozen edition.|A live query cannot replace the frozen snapshot without silently changing a published artifact. Derived renderings and external copies still need validation and correction.

{inferred: the examples above (inferred)} A read-time view is one way to avoid storing a dependent value. A generated or materialized representation, search index, cache or external artifact can still be justified by operational needs, but it introduces a maintenance or refresh obligation unless the database mechanism itself guarantees it. Record the authority, update and invalidation mechanism, what happens when it fails, and any recovery path. There is no measured query or update cost in this study; evaluate performance separately with representative data before choosing a materialization.

## Concrete simplification recommendations

{read: owner's message beginning "check if the the public_revision and archive_revision can both be removed"; ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/Edition.md} The owner accepted the public-revision, testimony-period and edition-cutoff simplifications, asked that derived values be non-writable without prescribing a mechanism, and retained explicit account restriction state. The specifications now define these as derived values; public and edition output shapes remain unchanged. The retained baseline is not an additional accepted permanent mechanism: the removal check follows.

### Check whether the baseline can also be derived

{read: ../docs/specs/data-model/Revision.md; ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/ParentalRequest.md; ../docs/decisions/0028-purge-secret-bearing-revisions.md; ../docs/decisions/0038-defer-irreversible-moderation-effects.md} The existing rules approve the current candidate, retain the last safe approved baseline while a newer edit is pending or returned, and normally clear superseded bodies. First approval on the parental path may precede confirmation and publication. Ordinary moderation can hide a testimony and later restore its retained safe approved revision; a purge can remove affected bodies, while a legal hold can require preservation without ordinary access.

History|Highest-sequence approved query|Check against the specification
-|-|-
A is approved and public; B is pending or returned|Select A.|Matches the safe-baseline rule, provided A remains eligible.
Current edit B is approved|Select B.|Matches ordinary approval when B becomes the approved revision; retain and erase content as required.
First candidate is approved before parent confirmation|The approved candidate exists, but the testimony remains `submitted`.|It is not a public or retained published baseline; publication still requires confirmation of that exact candidate.
Approved content is hidden for correction|An approved revision can still be selected.|Its existence or body alone does not establish that it is the retained safe baseline or authorize public access.
Latest approved body is purged|Selecting the latest approved row does not produce a usable body.|Do not fall back silently to an earlier body. The testimony can remain hidden without a safe baseline.
A mistaken hide is restored|Highest sequence selects the latest approved row.|The decision must target the retained safe approved revision. The cited rules do not explicitly establish that every retained safe revision eligible for restoration is the highest-sequence approved row after all hold and purge histories.

{inferred: the lifecycle comparison above (inferred); ../docs/specs/data-model/Revision.md#body-retention-and-access (read)} Result: removing the independent public reference is justified by the existing state and baseline rules. Removing the remaining baseline has not been proven behavior-preserving. Review state and sequence identify approved revisions, but do not by themselves establish that a body retained under an exceptional preservation obligation is safe or selected for restoration. This is a limitation of the evidence, not a claim that a specific older-revision restoration is permitted. Preserve the existing baseline and restoration behavior until a complete transition and retention analysis establishes an equivalent derivation; do not make a new rule forbidding an existing permitted restoration to force the query to work.

{inferred: ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/Revision.md; ../docs/specs/data-model/Edition.md; ../docs/specs/data-model/Account.md; ../docs/specs/data-model/ConsentRecord.md; ../docs/specs/data-model/ParentalRequest.md (read); operation analysis above (inferred)} The following comparisons explain the recommendations; the owner's subsequent decisions and baseline check are recorded above. Each identifies a write or consistency obligation that can disappear, the conditions under which it is safe, and the behavior and evidence that must remain. The accepted changes do not alter the public archive format.

### Derive the public revision from the baseline

{read: ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/Revision.md} In `published`, derived `public_revision` and `archived_revision` identify the same revision. In the other testimony states `public_revision` is absent, while `archived_revision` can remain in `awaiting-edit`.

{inferred: the current presence matrix and revision selection rule (read)} Deriving `public_revision` from the testimony state and retained approved baseline removes the independently maintained public-reference equality invariant and the extra pointer updates on approval and moderation hiding. Keep one baseline reference for this first change, without deciding that it is the final representation. The public view must still exclude contributor hiding and legal holds; a published testimony still needs a safe approved body. The baseline reference remains subject to ownership, approval and content guarantees.

{inferred: ../docs/specs/archive-format.md#testimony-record; ../docs/specs/data-model/Testimony.md (read)} No public or edition field needs to disappear: the selected revision still supplies the same body, language and identity. Check first publication, pending edits, ordinary moderation hiding, contributor hiding, legal holds, restoration, purge and withdrawal. Then compare removing the remaining baseline against the highest-approved-sequence query. Do that second removal only if all permitted restoration histories make the selection derivable; otherwise the explicit selection records an independent decision.

### Derive the testimony's edition period

{read: ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model.md#edition-periods; ../archive/schema/testimony.schema.json} `edition_period` is the UTC year of `received_at`; both are absent on the withdrawn tombstone. The public testimony schema nevertheless requires `edition_period`.

{inferred: those model and schema rules (read)} Keep `received_at` as the authoritative instant and calculate `edition_period` for domain reads and exports instead of maintaining a second mutable operational value. Submission no longer writes two facts that must agree, and there is no separate period to clear at withdrawal. Continue exporting the same public year; never expose the private instant. Verify UTC year boundaries, including an instant near midnight and 31 December, withdrawal, and the actual live and edition output. A query or generated value used for indexing is an implementation choice with unmeasured cost, not a second application-maintained source of truth.

### Derive an edition's cutoff from its identifier

{read: ../docs/specs/data-model/Edition.md; ../docs/specs/identifiers.md#edition-identifiers; ../archive/schema/registry.schema.json} Published edition identifiers have the form `<cutoff-year>.<revision>` and the cutoff is 31 December of that year. The public registry includes both identifier and cutoff.

{inferred: edition identifier and cutoff rules (read)} Use a single authoritative cutoff year and revision for an actual edition; derive the identifier and 31 December cutoff from them, or derive cutoff from a validated identifier. Do not maintain independently editable values for both. Publication still emits both fields in the existing registry and package metadata. Rehearsals accept a chosen cutoff and are not published Edition records, so they must not be forced into the annual-edition derivation. Validate identifier parsing, supported years, privacy revisions and the distinction between cutoff and snapshot instant before selecting a physical representation.

### Consider deriving account restriction state from its required reason

{read: ../docs/specs/data-model/Account.md; ../docs/specs/data-model/ModerationRecord.md} Account state has only `active` and `restricted`; `restriction_reason` is absent in the first and required in the second. Restriction and lifting are recorded moderation decisions.

{inferred: account state and presence rules (read)} Consider making the presence of the current restriction reason the one stored restriction fact and deriving `active` or `restricted` from it. Restrict and lift would then set or clear one current fact rather than synchronize a state and a reason. Keep the moderation decisions and authorization rules; the derived status does not establish that a restriction or lift was authorized. The trade-off is that the meaning of a null reason becomes security-sensitive, and the explicit lifecycle state may be easier for a custodian to understand. This is a smaller, less compelling simplification than the revision selection and period; retain the state if that clarity or a future independent state is needed. Verify read-and-delete permissions and races before changing it.

### Do not derive evidence or deadlines from today's policy by default

{read: ../docs/specs/data-model/ConsentRecord.md; ../docs/specs/data-model/ParentalRequest.md; ../docs/specs/data-model/SignInToken.md; ../docs/specs/data-model/Notice.md; ../docs/specs/data-model/ContextDocument.md} The model currently equates parental consent path with the under-16 declaration; it also sets token expiration from a stated duration and notice priority from reason. A context document's last history date equals `updated_on` when history exists, but the specification does not require history whenever `updated_on` exists.

{inferred: those fields and lifecycle rules (read)} Do not remove `consent_path` just because the current mapping is one-to-one without first settling how the path used at submission remains intelligible if policy changes. Do not replace an issued request's deadline with creation time plus a mutable current duration unless existing links retain their originally promised deadline. Likewise, deriving notice priority from today's reason mapping could change how an already received notice is treated; establish whether that is intended. Do not infer `updated_on` solely from optional history without first resolving the allowed case where the date exists and history does not. These are possible future simplifications, not current recommendations to erase evidence, reinterpret deadlines or invent missing history.

{inferred: ../docs/specs/data-model/Testimony.md; ../docs/specs/data-model/Revision.md; ../docs/specs/archive-format.md (read)} Keep `published_at`, `live_at`, public revision numbers, licence, consent and moderation evidence, and frozen edition content: they record historical events, grants or decisions that current state cannot reliably reconstruct. Keep legal hold and contributor hiding distinct; one cannot be derived from or cleared by the other. The model already derives attribution and testimony body, so those are existing simplifications, not additional fields to remove.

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
