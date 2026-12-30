# Decomposition strategies compared

## Strategies

1. Horizontal layers: presentation, domain services and persistence. This is the conventional Django arrangement, which the owner describes as thin but wide.
2. Feature slices: one slice per user-facing capability (submit, edit, moderate, publish, withdraw, edition, back office, accounts, reporting, browsing, context), each with its own rules and persistence calls.
3. Aggregate ownership: one module per table or aggregate (Testimony, Revision, ConsentRecord, ParentalRequest, ModerationRecord and so on), each exposing its own operations.
4. Event-driven: components publish domain events, and subscribers react asynchronously.
5. Lifecycle core with satellites (recommended): one tall component for the candidate lifecycle, including moderation decisions, consent gates, publication and deferred effects. Procedures for withdrawal and edition release call its operations. Narrow satellites depend only on contracts.
6. Separate services: a deployable per capability.

## Evaluation

Criterion|1 Layers|2 Slices|3 Aggregates|4 Events|5 Core and satellites|6 Services
-|-|-|-|-|-|-
Co-transactional rules kept in one transaction|Yes, but each layer must know the rule|Partly. Gates span slices|No. Approval spans several aggregates|No. Eventual consistency|Yes|No
One definition of the publication predicate|No. Copies in view, service and export|No. Copies per slice|No. Copies per aggregate|No|Yes|No
Context an agent needs|Whole domain|Its slice plus the shared rules it copies|Its aggregate plus its neighbours|Event schemas and subscribers|Its component, or the core contract|Its service and the wire contract
Independent testability|Poor|Good for satellites, poor for publication|Poor for approval|Poor, timing dependent|Good for satellites, exhaustive for the core|Good, costly
Duplicated mechanisms|High|High|High|Medium|Low with a shared-mechanism registry|High
Integration complexity|Low|Medium|High|High|Medium|Very high
Django compatibility|Native|Native|Native|Needs a broker or outbox|Native|Poor fit
Operational cost for one custodian|Low|Low|Low|Medium|Low|Very high
Risk of overdesign|Low|Low|Medium|High|Medium, if the core is kept pure|High

## Why the rejected options fail

Layers: every layer needs the whole candidate model. The view needs the predicate, the service needs the transition table, and the persistence needs the constraints. The predicate ends up written in each layer. This is the form of the owner's observation that the layers are thin but wide.

Feature slices: the publication predicate is needed by publish, moderation, browsing, search, edition selection, data URLs and withdrawal verification. Each slice would encode its own copy and they would drift. The two-gate race cannot be owned by "publish", because moderation and parental confirmation are separate slices. Slices suit the satellites only (context, reporting).

Aggregates: the transaction that approves a candidate updates the revision, reads the consent and parental request, changes the testimony and allocates a public ID. If each aggregate owns its table, the cross-aggregate change becomes a choreography whose correctness no one owns, and the data model's rule against enforcing cross-object rules in triggers then forces a coordinator anyway.

Events: the publication gate must be evaluated atomically against current state. The specifications require that a hide "immediately blocks public access" ([testimony](../../docs/specs/data-model/Testimony.md#contributor-hiding)), which excludes eventual consistency for visibility. Events are useful only as durable after-commit work, and the outbox already provides that.

Services: [ADR 0002](../../docs/decisions/0002-single-eu-vps.md) chooses a single EU VPS, and [ADR 0006](../../docs/decisions/0006-archive-first-replaceable-application.md) and [ADR 0010](../../docs/decisions/0010-stack-django-postgresql.md) choose a Django application. A service split costs far more than one custodian can operate.

## Why the core and satellites option is recommended

It keeps one owner for the candidate lifecycle. Procedures call that owner's named operations rather than writing its tables, and satellites depend only on published contracts. This follows the project's [causal simplicity convention](../../AGENTS.md#causal-simplicity-and-proportionality): one authoritative mechanism where one suffices, and decisions that can be traced. It also follows the requirement that business rules stay free of the ORM and SQL ([AGENTS.md](../../AGENTS.md#development)).

The option does not make the core narrow. The owner's intuition of tall and narrow components holds for the satellites and not for the core. The core is tall and deep, but it can be a pure component with inputs made of candidate facts and outputs made of a write set and an effect list. That form can be checked exhaustively, which is the strongest verification available here.

## Where tall and narrow does hold

Component|Shape|Depends on
-|-|-
Archive writer|Narrow. Frozen records in, bag out|Its record types and schemas only
Rendering|Narrow. Source text in, safe HTML and plain text out|Nothing internal
Notifications|Narrow. Named messages and an outbox|Shared types
Recovery journal|Narrow. Durable append and verified load|Nothing internal; semantics are supplied by the withdrawal owner
Context and reference|Narrow. Repository files|Rendering
Identity and access|Narrow to medium. Accounts, tokens, rate limits|Notifications
Lifecycle core|Tall. Candidate lifecycle, decisions, gates, publication|Shared types and the notification outbox
Withdrawal and edition|Tall procedures. External effects|Lifecycle contracts, the journal, notifications
