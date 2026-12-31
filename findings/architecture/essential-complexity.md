# Essential complexity and coupling

## Governing facts

The specifications already describe the domain precisely. The counts below come from the files as they stand.

- Sixteen object models under [data model](../../docs/specs/data-model.md), each with conceptual types, field policies, presence matrices and named transitions.
- Testimony states: four (submitted, published, awaiting-edit, withdrawn). Revision review states: three (pending, approved, returned). Account states: two (active, restricted).
- Eleven moderation decisions in one enumeration ([ModerationRecord](../../docs/specs/data-model/ModerationRecord.md)), several of which have deferred irreversible effects.
- Thirty-three active rows in the [retention schedule](../../docs/specs/retention.md#schedule), and seventeen places where personal data can live ([deletion lifecycle inventory](../../docs/specs/deletion-lifecycle.md#inventory-of-places)).
- Two publication gates: moderator approval and, on the parental path, parental confirmation of the same candidate. A standing-authorization rule covers later edits.
- Restrictions that act independently of lifecycle state: contributor hiding, legal hold, account restriction, and the state of each edition package.

## Invariant families and where they can be guaranteed

Family|Examples|Where it can be guaranteed
-|-|-
Row-local data integrity|Presence matrices, enumerations, lengths, the consent path check on one row|Database constraints in the persistence adapter
Cross-row data integrity|Revision sequence, revision ownership, one testimony per account|Foreign keys and unique indexes. A unique index gives at most one; the other half of an "exactly one" rule needs a separate mechanism (see [specification defects](open-decisions-and-limits.md))
Cross-object and transitional rules|Parental path only for under-16 declarations, identity limits for under-16 testimony, publication gates, permitted transitions|Domain core, enforced by named operations. The data model rejects triggers for these ([constraint 3](../../docs/specs/data-model.md#constraints))
Concurrency|Confirmation racing approval or expiry, a deferred effect against an appeal, a stale candidate|Row locks in a documented order, or compare-and-set. Constraints cannot express these
Public visibility|Eligibility on every public response, edition selection|Domain predicate, filtered view, restricted role, and conformance tests
External effects|Hosted packages, caches, mail, journal, search engines, mirrors|No transaction covers them. Phases, an outbox, a journal and fail-closed behavior
Time|Sign-in validity, parental request expiry, review windows, retention clocks|Domain functions over instants, and an idempotent daily job
Judgment|Moderation reading, under-16 classification, display-name plausibility, review of unfamiliar languages|A human decision, recorded in the case

## Coupling clusters

### Candidate lifecycle

Testimony, Revision, ConsentRecord, ParentalRequest, the moderation decision that produced a transition, public ID allocation, and the hiding and hold fields are coupled across transitions. The evidence is in the [state transitions](../../docs/specs/data-model/Testimony.md#state-transitions) and the [revision rules](../../docs/specs/data-model/Revision.md). [ConsentRecord](../../docs/specs/data-model/ConsentRecord.md) constraint 4 requires confirmation of the exact candidate or standing authorization. When direct confirmation is needed, [ADR 0042](../../docs/decisions/0042-parallel-parental-confirmation.md) places it before moderation; confirmation does not publish, and approval without required consent refuses.

### Edition and withdrawal

Membership of a testimony in an edition is a fact written when the edition is frozen. It cannot be derived from live data, because the withdrawal list must name the editions that actually contained the testimony ([withdrawal list](../../docs/specs/archive-format.md#withdrawal-list)). The release state and download gate of each package are facts too. An edition build reads the public projection at a recorded snapshot. A verified withdrawal must disable downloads and record a replayable instruction outside the database before erasing anything ([withdrawal procedure](../../docs/specs/deletion-lifecycle.md#testimony-withdrawal-procedure), [backups](../../docs/specs/deletion-lifecycle.md#backups)).

### Notifications and case records

Where a statement email is required, the [back office](../../docs/specs/back-office.md#applying-decisions) records a pending outbox message in the decision transaction and the application attempts it after commit. Known transient failures are retried manually, and uncertain sends are investigated. Case events are written by many operations, so the case is a shared sink with one owner.

### Identity

Accounts, sign-in tokens, rate-limit counters and the restricted identification store have their own lifetimes. The identification store must not link to accounts, testimonies or revisions ([IdentificationRecord](../../docs/specs/data-model/IdentificationRecord.md), rule 4). Account closure is the awkward case. [Account](../../docs/specs/data-model/Account.md) says closure withdraws the testimony, writes the identification record and deletes the account row "in the same operation". The deletion lifecycle orders it as withdrawal first and then closure, and withdrawal is phased. The two can be reconciled only by making account row deletion the final phase of the withdrawal procedure. The wording should say so.

## Essential and removable complexity

Essential under the stated requirements: the two-gate publication rule, independent restrictions, deferred irreversibility, immutable editions with privacy revisions, edition membership as a fact, external effects, time windows, and judgment.

Already removed by the specifications: the stored public revision (derived in the [data model](../../docs/specs/data-model/Testimony.md)), the edition period (derived from `received_at`), and the edition cutoff (derived from the identifier, per [Edition](../../docs/specs/data-model/Edition.md)).

Candidates for later removal, not yet decided: the stored `archived_revision` baseline, which is kept until the restoration history is proven (see [open decisions](open-decisions-and-limits.md)); and the account state, which could be derived from the restriction reason, a small gain.

Tempting but not removable: edition membership, consent evidence, and the recovery journal. The journal cannot be replaced by database state, because the database is what a restore may roll back.

## Reading the specifications as decomposition material

The specifications already supply presence matrices and transition tables per object, a named list of decisions and back-office actions, a public allow-list in the field policies, the list of external effects, the named durations, and the ordering rules in the decision records. Three things are needed for implementation: a single owner for each shared mechanism, a lock order for multi-row operations, and an explicit phase list for each multi-system procedure. The lock order is now stated in the [concurrency spec](../../docs/specs/concurrency.md#lock-order). The component boundaries and contracts in the following files supply the other two.
