# Components, communication and contracts

## Component map

Component|Owns|Responsibility|Depends on
-|-|-|-
shared|Nothing persistent|Pure types: UTC instants, canonical public IDs, enumeration codes, the outcome taxonomy|Nothing
lifecycle|Testimony, Revision, ConsentRecord, ParentalRequest, ModerationRecord, public ID allocation, hiding and hold fields|Candidate lifecycle, the eleven moderation decisions, consent gates, publication, deferred effects, and the one erase plan|shared, notifications, identity primitives
withdrawal|WithdrawalRequest and the phase record of each withdrawal or account closure|Ordered, durable phases for withdrawal and for account closure|lifecycle, editions, recovery-journal, notifications, identity
editions|Edition, edition membership, release and download gate, registry, privacy revisions|Freeze, build, validate, release, disable, supersede|public-read, archive, recovery-journal
public-read|Public allow-list, the filtered view, the restricted database role, search index|Public responses (200, 404, 410), data URLs, selection for editions|lifecycle (predicate only), archive (record builders), rendering
archive|Archive schemas (copies under `archive/schema`), record builders, bag writer|Turn frozen records into a verifiable bag, with index, withdrawal list, README and licence text|rendering
rendering|Nothing|CommonMark source to sanitized HTML, plain text and search text|Nothing
identity|Account, SignInToken, rate-limit counters, moderator credentials, keyed hashing, restricted identification store|Sign-in, sessions, request verification, account state, restriction primitive|notifications, shared
notifications|Message catalogue, outbox rows ([OutboxMessage](../../docs/specs/data-model/OutboxMessage.md)), delivery status|Named bilingual messages, outbox writes, post-commit attempts and manual retries|shared
recovery-journal|The independent recovery log|Typed records of erased targets, restrictions, and allocation floors; durable writes; verified load|shared
reporting|Notice, PendingReport|Report intake, email confirmation, priority from reason, urgent alerts|lifecycle, identity, notifications, back-office case primitive
back-office|OperatorCase, CaseEvent, task lists|Individually confirmed actions dispatched to owners, result display|All operation entry points
context|Context and reference sources in the repository|Validation and publication of context pages and reference records|rendering, archive record builders
composition|Nothing|Settings, routes, management commands, systemd timers, logging configuration|Everything, through entry points only

The table follows the Django app convention: one app per domain area with a model. Pure components (shared, rendering, archive) are plain packages, not Django apps.

## Dependency model

```mermaid
flowchart TD
  lifecycle(("lifecycle core"))
  backoffice[back-office] -->|"CaseAction / DecisionResult"| lifecycle
  backoffice -->|"WithdrawalRequest / WithdrawalResult"| withdrawal
  backoffice -->|"ReleaseCommand / ReleaseResult"| editions
  backoffice -->|"NoticeInput / CaseRef"| reporting
  backoffice -->|"RestrictionCommand / Outcome"| identity
  reporting -->|"TestimonyRef / Priority"| lifecycle
  reporting -->|"VerifiedEmail"| identity
  reporting -->|"MessageRequest"| notifications
  withdrawal -->|"ErasePlan / EraseResult"| lifecycle
  withdrawal -->|"DisableRequest / BlockResult"| editions
  withdrawal -->|"JournalVersion / Durable"| journal[recovery-journal]
  withdrawal -->|"MessageRequest"| notifications
  withdrawal -->|"VerifiedRequest"| identity
  editions -->|"SelectionQuery / EligibleSet"| publicread[public-read]
  editions -->|"FrozenRecords / Package"| archive
  editions -->|"JournalVersion"| journal
  publicread -->|"EligibilityPredicate"| lifecycle
  publicread -->|"RecordProjection"| archive
  publicread -->|"MarkdownSource / Html"| rendering
  archive -->|"MarkdownSource"| rendering
  context -->|"MarkdownSource"| rendering
  context -->|"RecordInput"| archive
  lifecycle -->|"RestrictionPrimitive"| identity
  lifecycle -->|"OutboxRow"| notifications
  identity -->|"MessageRequest"| notifications
  lifecycle -->|"UTCInstant / PublicId"| shared
  identity -->|"PublicId / KeyedHash"| shared
  notifications -->|"LocaleCode"| shared
  journal -->|"InstructionRecord"| shared
  style lifecycle stroke-width:4px
```

Each edge is a dependency, labelled with the request and result types that cross it; results return along the same edge. The graph is acyclic. The lifecycle does not depend on public-read, withdrawal or editions. Public-read depends on the lifecycle only for the predicate, so the predicate has one definition. The composition root depends on everything and owns no fact.

## Communication model

- Operations: a component exposes named operations with typed inputs, typed results and explicit outcomes. Callers in other components invoke them. No component writes another component's tables.
- Primitives: where the owner of a decision must write another component's state in the same transaction, it calls that component's primitive, such as "set account restriction" or "append case event". Primitives carry no policy. The decision owner decides.
- Reads: a component reads another's facts through the owner's query function or, for the public, through the public-read view.
- Effects after commit: statement emails and other external notices are rows in the notification outbox, written inside the deciding transaction and attempted by the application immediately after commit. Known transient failures require manual retry; interrupted or uncertain sends require custodian investigation before a resend.
- External durability: the journal receives versions recording erasures, restrictions and high-water marks before the database action they protect; removals are written after it.
- Hosted downloads: a per-request gate, owned by editions, decides whether a package is served.
- No event bus. Derivative invalidation, if kept, is an outbox row consumed by the owner of the caching mechanism (see [open decisions](open-decisions-and-limits.md)).

## Ownership rules

These rules are recommendations that follow from the analysis, not existing decisions.

1. Single owner of facts. Each record is written by one component.
2. Co-transactional rule. State that must commit together is decided by one owner. Other components contribute through primitives.
3. Composite operations belong to the decision owner. Account closure is a withdrawal phase, not an identity operation. A moderator's restriction of an account is a lifecycle operation that calls identity's restriction primitive and refuses the pending candidate in the same transaction.
4. Lock order. Every operation that locks more than one row follows the [lock order](../../docs/specs/concurrency.md#lock-order): account, testimony, withdrawal request, revision, consent record, parental request, moderation record, operator case, outbox message, edition gate. The lifecycle uses the part from testimony to operator case. The edition gate comes last. A protective operation writes its restriction, takes the gate and disables the packages the registry shows. An activation that locks the gate first is disabled when the protective operation gets the gate. An activation that locks it afterwards must read the restriction after taking the gate, and is refused. This follows from the spec order; a two-connection test should confirm it.
5. Identifier order: allocate the public ID, record the high-water mark in the journal, commit, then expose. The specifications allow gaps, so a failure after the mark is harmless ([identifiers](../../docs/specs/identifiers.md#public-id-syntax), [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups)). The log also retains the public revision floor for each testimony so exposed revision numbers are not reused.
6. One erase plan. The deletion order is stated once, as the [erase order](../../docs/specs/deletion-lifecycle.md#erase-order), and each reference's deletion action once, in the [references table](../../docs/specs/data-model.md#references-and-deletion). The lifecycle computes its plan from them, and the tests check the plan.
7. Recheck after locking. A fact read before an operation takes its locks, such as a credential's target and validity, a candidate read for a confirmed decision, or a job's list of due work, is checked again under the lock. Finding a fact is not permission to act on it later ([concurrency conflicts](../../docs/specs/concurrency.md#conflicts-and-their-resolution), conflict 6).
8. Intake. The first-submission allowance set in the [back office](../../docs/specs/back-office.md#intake) is consumed in the submit transaction. Competing first submissions serialize on the place where the count is kept, not only on their own account rows. The specification sets the limit and the switch but does not say where the count lives. Proposal: a counter row that submission locks. The owner must settle this.

## Shared mechanisms and their single owners

Each mechanism below must have exactly one implementation. A second copy is a defect, the same as a duplicated URL helper written four times.

Mechanism|Single owner|Other users
-|-|-
Public eligibility predicate|lifecycle|public-read, editions, withdrawal verification, data URLs
Public field allow-list and projection|public-read|editions (through selection), data URLs, search
Public ID parsing, formatting and allocation|shared (parse and format), lifecycle (allocation)|Every component that shows or cites an ID
UTC instants and the date projection|shared|lifecycle, archive, public-read
Keyed hashing for tokens and derived identifiers|identity|lifecycle (parental token hash), withdrawal, reporting
Rate limiting|identity|reporting, sign-in, submission
Locale selection for mail|notifications (explicit locale on every send)|identity, reporting, lifecycle
Markdown rendering|rendering|public-read, archive, context
Outbox writing and sending|notifications|lifecycle, withdrawal, reporting, identity
Deletion plan for a testimony|lifecycle|withdrawal, moderation remove, account closure
Outcome taxonomy (stale candidate, precondition failure, forbidden, not found)|shared|Every component

## Component specifications

Each specification states what must be known before implementation can start. Invariant identifiers (I1 and so on) refer to the [invariant matrix](invariants-and-global-complexity.md).

### shared

- Purpose: pure value types and parsers used across the application.
- Owns: no persistent data.
- Must enforce: canonical public ID spelling, `[1-9][0-9]*`, with no normalization (I20).
- Must not: contain policy, database access or framework imports.
- Needed before starting: [data model conventions](../../docs/specs/data-model.md#conventions), the [identifier rules](../../docs/specs/identifiers.md#exact-matching).

### lifecycle

- Purpose: the candidate lifecycle, the moderation decisions, consent gates, publication, hiding, holds, deferred effects, and the erase plan.
- Owns: Testimony, Revision, ConsentRecord, ParentalRequest, ModerationRecord, the public ID sequence.
- Shape: a pure core that takes candidate facts and returns a write set and an effect list, and an adapter that loads facts, takes locks, applies the write set and writes outbox rows. The pure core has no framework imports.
- Must enforce: I2, I3, I4, I5, I6, I7, I8, I9, I18 (the notification part), I24, I25.
- Must not: write authorization decisions for other components, or call hosting, mail or the journal directly.
- Needed before starting: the [concurrency spec](../../docs/specs/concurrency.md), the [testimony](../../docs/specs/data-model/Testimony.md), [revision](../../docs/specs/data-model/Revision.md), [consent](../../docs/specs/data-model/ConsentRecord.md), [parental request](../../docs/specs/data-model/ParentalRequest.md), [moderation record](../../docs/specs/data-model/ModerationRecord.md) and [public identity](../../docs/specs/data-model/PublicIdentity.md) specifications, [ADR 0033](../../docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md), [ADR 0038](../../docs/decisions/0038-defer-irreversible-moderation-effects.md) and [ADR 0042](../../docs/decisions/0042-parallel-parental-confirmation.md). About 370 lines of object specification plus these decisions.

### withdrawal

- Purpose: ordered, durable phases for testimony withdrawal and account closure.
- Owns: WithdrawalRequest and its phase record.
- Phases, in the order the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#testimony-withdrawal-procedure) and [backups](../../docs/specs/deletion-lifecycle.md#backups) require: verify the request (identity); disable hosted downloads (editions); record the erasure in the journal, and verify it (recovery-journal); erase through the lifecycle erase plan; invalidate derivatives (outbox); update the withdrawal list; schedule privacy revisions (editions); list manual follow-up; notify the contributor; record completion evidence. Account closure is the last phase, after the identification record is written.
- Must enforce: I12, I13 (procedure part).
- Must not: contain a generic workflow engine. The phase list is explicit and the current phase is stored in the case.
- Needed before starting: the deletion lifecycle, the journal decision (see [open decisions](open-decisions-and-limits.md)) and [ADR 0022](../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md).

### editions

- Purpose: freeze, build, validate, release, disable and supersede edition packages.
- Owns: Edition, membership, gate state, the editions registry, privacy revisions.
- Operations: freeze (one repeatable-read transaction at the snapshot, writing membership); build (through archive, into staging); validate; release (re-check restrictions and set the gate in one transaction); disable (immediate, through the gate); supersede. Release and disable both lock the edition gate row ([concurrency conflicts](../../docs/specs/concurrency.md#conflicts-and-their-resolution), conflict 5), so a second release or disable waits for the first.
- Must enforce: I10, I11.
- Must not: evaluate eligibility itself. It selects through public-read.
- Needed before starting: the [archive format](../../docs/specs/archive-format.md), [ADR 0033](../../docs/decisions/0033-freeze-editions-and-separate-privacy-corrections.md), the [identifiers for editions](../../docs/specs/identifiers.md#edition-identifiers).

### public-read

- Purpose: what the public sees, and nothing else.
- Owns: the allow-list, the filtered view, the restricted role, the search index.
- Must enforce: I1, I14 (projection part), I8 (read part), public response codes and tombstones.
- Must not: duplicate the predicate. The view is written from the predicate's definition and checked against it by conformance tests.
- Needed before starting: [public read boundary](../../docs/specs/data-model.md#public-read-boundary), [HTTP semantics by state](../../docs/specs/identifiers.md#http-semantics-by-testimony-state), [data URLs](../../docs/specs/identifiers.md#data-urls).

### archive

- Purpose: turn frozen records into a verifiable bag.
- Owns: the record schemas (copies under `archive/schema`), the builders, the bag, the index, the withdrawal list and the README and licence texts.
- Input: plain typed records. It has no database, no framework and no knowledge of lifecycle rules.
- Must enforce: I14 (schema and structure part), format rules in the [archive format](../../docs/specs/archive-format.md#principles).
- Needed before starting: the archive format, the schema files, and fixtures written from the schema examples.

### rendering

- Purpose: CommonMark source to sanitized HTML, plain text and search text.
- Must enforce: I19 (no raw HTML, only http and https links, `rel="ugc nofollow noopener"`, no images, heading rebasing).
- Needed before starting: the [text format](../../docs/specs/data-model/Testimony.md#text-format).

### identity

- Purpose: accounts, sign-in, sessions, request verification and the restricted identification store.
- Owns: Account, SignInToken, rate-limit counters, moderator credentials, IdentificationRecord, the keyed hashing helper.
- Primitives offered: verify freshness (a magic link or a sign-in within the last 15 minutes), set restriction, write an identification record, close the account row.
- Must enforce: I15, I21, I22, I23.
- Needed before starting: [Account](../../docs/specs/data-model/Account.md), [SignInToken](../../docs/specs/data-model/SignInToken.md), [IdentificationRecord](../../docs/specs/data-model/IdentificationRecord.md), [ADR 0003](../../docs/decisions/0003-email-magic-link-auth.md), [ADR 0040](../../docs/decisions/0040-moderator-sign-in-without-email.md).

### notifications

- Purpose: transactional messages with reviewable French and English texts.
- Owns: the message catalogue (one plain-text template per message name, both languages), the outbox and delivery evidence.
- Operations: enqueue (inside the caller's transaction, with an explicit locale and no default); attempt messages after commit or manually retry known transient failures, recording the outcome and withheld reasons. Only one attempt processes a given message at a time; an interrupted or uncertain send is investigated before any resend, which can produce a duplicate ([concurrency conflicts](../../docs/specs/concurrency.md#conflicts-and-their-resolution), conflict 7; [ADR 0045](../../docs/decisions/0045-at-least-once-transactional-mail.md)).
- Must enforce: I18.
- Must not: be given prose. Callers supply facts, not sentences.
- Needed before starting: [ADR 0043](../../docs/decisions/0043-reviewable-bilingual-messages.md) and the [moderation record](../../docs/specs/data-model/ModerationRecord.md) notification rule.

### recovery-journal

- Purpose: independent durable recovery log used during offline reconciliation. Manual investigation and temporary unavailability are permitted within the [launch risk frontier](../../docs/specs/launch-risk-frontier.md#recovery); a general automatic replay engine is not required.
- Must enforce: I13 (durability and verified load), with a fail-closed rule when it is missing or unverified.
- Must not: retain erased values, testimony text or account email.
- Needed before starting: the recovery log rules and storage selection in the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups).

### reporting

- Purpose: report intake and triage.
- Owns: Notice and PendingReport.
- Must enforce: I24.
- Must not: hide or hold anything automatically. An urgent report alerts the custodian only.
- Needed before starting: the [reports specification](../../docs/specs/reports.md).

### back-office

- Purpose: the custodian's working surface.
- Owns: OperatorCase and CaseEvent and the task lists. Actions are confirmed individually; there is no session-wide staging tray.
- Must enforce: I26.
- Must not: contain decision logic or write domain tables. It dispatches named actions to owners and displays their results.
- Needed before starting: the [back office specification](../../docs/specs/back-office.md) and [ADR 0039](../../docs/decisions/0039-staged-back-office-work.md).

### context

- Purpose: context pages and reference records, held in the repository.
- Must enforce: reference and context identifiers, and that every page is published through the same rendering and archive rules.
- Needed before starting: the [context document](../../docs/specs/data-model/ContextDocument.md) and [reference record](../../docs/specs/data-model/ReferenceRecord.md) specifications.

### composition

- Purpose: wiring only. Settings, routes, the management commands `purge_expired`, `erase_on_restore` and `export_edition`, the systemd timers, and logging that records no raw IP address.
- Must enforce: I16 (the daily job calls owners' operations, is idempotent, and reports counts), I24 (logging part).
- Must not: contain business rules.

## Lifecycle operations

These are the operation contracts that the lifecycle owner exposes. Each lists its preconditions, its writes, its outbox rows, its lock order and its failure behavior.

- Submit. Preconditions: the account is active and not restricted, the account has no testimony, submissions are not paused, and the declared age band and consent path agree. Writes: a submitted testimony, a pending first revision, a consent record, a parental request where required, and an identification record through identity's primitive. A refusal writes nothing. The one-testimony-per-account rule makes a retried submit detectable. Locks: the account, then the intake counter (rule 8), before any testimony exists.
- Save edit. Preconditions: no applicable scheduled effect or active hold blocks the edit ([hold](../../docs/specs/data-model/Testimony.md#active-legal-hold-operational)). Writes: a new pending revision with the next sequence, its consent record, a changed hiding mode if requested, and the supersession of an earlier candidate's parental request. An under-16 declaration on a self-consented live baseline moves the testimony to awaiting-edit in the same transaction ([age-declaration review](../../docs/specs/data-model/Testimony.md#conflicting-age-declaration)). The visibility restriction for that hide is written to the journal before the commit, as [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups) rule 2 requires. If the commit then fails, the surplus restriction is harmless, as the same rule allows.
- Decide candidate. Preconditions: the named candidate is still the latest, so a stale decision is refused, and the decision is permitted from the current state. Writes: the moderation record and state transition; ordinary refusal triggers prompt erasure subject to holds and the recovery log, while unreviewable closure and published removal have deferred effects where specified. Quarantine sets a hold pointer; restrict-account uses identity's primitive. Outbox: the statement email.
- Approve. Required consent must already be present. The approval installs the baseline and evaluates publication and exposure under the hold and hiding rules; absent required consent, approval is refused.
- Confirm parental. Preconditions: the receipt token hash matches, the request has not expired, and the request still names the exact current candidate. Writes: the parental fields on the consent record and deletion of the request. The candidate enters moderation; confirmation does not publish it.
- Apply due effects. For each scheduled record that is due, lock the testimony, re-check that no appeal is open and that the record is still scheduled, apply the effect as an immediate decision, and mark it applied. A duplicate run changes nothing.
- Set contributor hiding. Writes the hiding mode and an outbox row that invalidates derivatives. Clearing hiding never exposes unapproved text and never clears a hold.
- Open and lift hold. Opening writes the quarantine record and the pointer together. Lifting writes a lift-hold record and clears the pointer together.
- Erase plan. Given a testimony and a scope, it returns the ordered list of rows to clear or delete and the rule for each, computed from the presence matrices. Withdrawal, removal and account closure use it.

## Withdrawal sequence

```mermaid
sequenceDiagram
  participant B as back-office
  participant W as withdrawal
  participant E as editions
  participant J as recovery-journal
  participant L as lifecycle
  participant N as notifications
  B->>W: start withdrawal (verified request)
  W->>E: disable downloads of containing packages
  E-->>W: block verified
  W->>J: write the erasure record
  J-->>W: durable
  W->>L: erase (one transaction, erase plan)
  L->>N: outbox rows (statement, invalidation)
  W->>E: schedule privacy revisions
  W->>B: completion or open follow-up
```

Each arrow that crosses the database boundary can fail or be interrupted. The case records the current phase. After an interruption, the phase tells the custodian where to look, not what happened. The rules for that are in the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups).
