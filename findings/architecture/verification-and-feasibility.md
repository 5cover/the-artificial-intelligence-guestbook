# Verification and autonomous feasibility

## What each kind of evidence establishes

Four kinds of evidence are used below. The labels matter, because the specifications warn that a passing test is not a proof.

- Exhaustive checks: a finite model is checked over every state. This is complete for the model, not proof about the code. It is the strongest evidence available for the lifecycle, because its discrete state space is small. The facts that matter (lifecycle state, hiding, hold, candidate presence and body presence, consent path, edition state) multiply to a few hundred combinations.
- Mechanical checks: constraints, import boundaries, schema validation, bag validation with an independent BagIt implementation, and conformance of specification tables to code. These run without a person.
- Empirical tests: concurrency with two connections, fault injection at each phase boundary, replay of older snapshots, sentinel leak tests, and hostile input corpora.
- Review: moderation, legal text, statement wording, parental assurance and the design of new mechanisms.

No part of the system is proven correct. The exhaustive checks come closest, and they cover the model rather than the adapter. The adapter is checked by model-based tests against the model.

## Verification by component

Component|Primary evidence|Notes
-|-|-
shared|Unit tests; boundary tests for time and IDs|I20
lifecycle (pure core)|Exhaustive state tests; property-based stateful tests over operation sequences; a conformance test that parses the transition and presence tables in the specifications and compares them with the code|The specification table is the oracle. A mismatch fails the build. I2, I3, I5 to I9, I25
lifecycle (adapter)|Constraint negative tests (one per constraint, [data model rule 4](../../docs/specs/data-model.md#constraints)); model-based tests that run the same operation sequences against the pure core and the adapter and compare observable state; two-connection race tests, including the intake count and a credential rechecked after its lock|The model-based comparison is the main check that the adapter does what the core says
withdrawal|Phase fault injection, with interruption after each phase; a replay test from an older snapshot; a check that each erasure has a prior durable log record|Such tests must cover recovery and failure ordering
editions|Interleaving tests with a restriction at each boundary of freeze, build and release; predecessor and successor comparison; membership tests|I10, I11
public-read|Exhaustive comparison of the view with the predicate over the state combinations; role tests (base tables not readable by the public role); sentinel tests on every public surface|I1, I14 (projection)
archive|Pure tests with fixtures; schema validation; bag validation with an independent BagIt library; read-back of canonical records against the frozen input; sentinel tests on real packages|The [build steps](../../docs/specs/archive-format.md#building-and-validating) already require most of these
rendering|Hostile input corpus; property tests on output (no tags outside the allow-list, links restricted, no images); golden files for headings|I19
identity|Unit tests for single use and expiry; response comparison for enumeration; keyed-hash path tests; freshness tests per action|I15, I21 to I23
notifications|Completeness test for each message name in both languages; a test that the locale is required; crash test between send acceptance and status save|The interrupted send remains visible for investigation; a manual resend may duplicate it, and acceptance is not receipt
recovery-journal|Append-only and verification tests; fail-closed tests when missing or unverified; an infrastructure restore drill|The drill cannot run in continuous integration
reporting|Mapping table tests from reason to priority; rate-limit tests; state tests after an urgent report|I24
back-office|Task-list and individual-action confirmation tests; import rules that forbid decision logic|I26; no session-wide tray is required
context|Validation of pages and records; rendering through the shared renderer|I19
composition|Idempotent job tests; conformance of the retention categories to jobs|I16

## Architectural fitness functions

These are checks that keep the decomposition true over time. They are cheap, mechanical and specific.

- Import boundaries. Each component may import only its declared dependencies. The pure core may not import the framework or the ORM. An import-boundary checker, such as Import Linter, is the obvious tool. It is not a current dependency of the project and its name and version must be verified before it is added.
- One owner per mechanism. A test checks that each shared mechanism in the table in [components and contracts](components-and-contracts.md#shared-mechanisms-and-their-single-owners) is imported from its owner. A duplicate-code detector in continuous integration catches a helper written four times under four names. Pylint's duplicate-code check is one option to verify.
- Specification conformance. A test parses the field policies, presence matrices and transition tables in the [data model](../../docs/specs/data-model.md) and compares them with the code. It also rejects a field without a policy and an unknown policy name, as the data model requires.
- Sentinel tests. Each object carries private sentinel values in fields that must not appear. Tests scan every public response, edition and search result for them. This is a regression check, not a proof that no leak exists.
- Negative constraint tests. The data model requires a test for every constraint that tries to create the invalid state and expects a failure. A check that lists constraints and tests can enforce that requirement.

## Integration and composition

Individually verified components do not establish system correctness. The integration strategy checks what composition adds.

- Model-based end-to-end runs. Random operation sequences run through the real operations and the pure model. Their observable state and public eligibility must agree at each step.
- Visibility sweep. After every hide, withdrawal, restriction or edition change, every public path returns the required response, including search and data URLs. A cached response is the known gap (open decision D1).
- Release race. A restriction arrives at each point between freeze, build and release. The package must not be served after the restriction.
- Restore drill. A snapshot from before an erasure is restored onto a temporary machine, the journal is loaded independently, the journal state is replayed, and the public surface is checked. The [testing and drills](../../docs/specs/deletion-lifecycle.md#testing-and-drills) section requires this before launch and yearly.

Not verifiable here: that a hosting control took effect, that a mirror honoured the withdrawal list, that an email was delivered, and that a legal analysis is correct.

## Autonomous implementation feasibility

The question is whether an implementation agent can build a component from its contract alone, without the rest of the application's history.

Component|From contract alone|Limiting factor
-|-|-
shared|Yes|None
rendering|Yes|Security corpus is large but self-contained
archive|Yes, from schemas and fixtures|Bag validation library behaviour must be checked
notifications|Yes|Message texts need owner review
recovery-journal|Partly|Typed-log reconciliation and storage behavior still need an implementable contract and verification within the accepted risk frontier
context|Yes|Content, not code, is the work
identity|Mostly|Magic-link library choice is open ([ADR 0010](../../docs/decisions/0010-stack-django-postgresql.md))
public-read|Yes, given the predicate contract and the allow-list|Conformance tests need the core
editions|Partly|The selected per-request gate and release coordination need implementation and verification before the first hosted edition
reporting|Yes|Depends on lifecycle decision contracts
back-office|Partly|Dispatch depends on every owner's signatures
withdrawal|Partly|Phase list is explicit; uncertain external effects and recovery require the specified investigation and coordination
lifecycle core|Partly. Needs a human-written transition contract|The core's rules are judgment-heavy and interacting. It is one serial task

Three components can be implemented in parallel right away without any shared file: archive, rendering and notifications. Context and the journal's storage layer can follow. The lifecycle core must be serial and owned by one agent or person, because every other stateful component depends on its decisions.

What an implementation agent should receive:

- Its component specification from [components and contracts](components-and-contracts.md).
- The operation signatures and contracts it calls, not the internals of other components.
- The relevant specification sections and the invariant IDs it must enforce.
- The shared mechanisms registry and the tests it must pass.

What it may ignore: other components' implementations, the history of earlier attempts, and specifications for objects it does not own.

Decisions it may make: algorithms and data structures inside the component, private helpers, and test structure.

Conditions under which it must stop and escalate:

- It needs a fact owned by another component that the contract does not provide.
- It needs a new lock order, or a new cross-component write.
- It needs a shared mechanism that does not exist, or one that exists in a different component.
- It finds a contradiction in the specifications, such as the one in [open decisions](open-decisions-and-limits.md).
- It needs a new dependency.

Acceptance criteria: the component's tests pass, its invariant IDs are covered, its import boundaries hold, and no shared mechanism is duplicated.

## Independent review

A reviewer in a fresh context receives the component contract, the implementation, its tests and the specification excerpts. It does not receive the implementer's reasoning. It checks the code against the invariant IDs, the shared-mechanisms table and the import rules. Findings are recorded against those IDs. This follows the owner's observation that an agent reviewing its own work in the same context tends to accept it. The reviewer's independence is the point of the process, so the reviewer must not be given a summary written by the implementer.

## Implementation order

Tier 0, in parallel: shared, rendering, archive, notifications core, recovery-journal storage, context content pipeline.

Tier 1: the lifecycle pure core with specification conformance, and identity.

Tier 2: the lifecycle adapter with model-based and race tests, public-read with its conformance tests, and reporting.

Tier 3: editions, withdrawal and back-office.

Tier 4: integration drills, including the restore drill and an edition rehearsal.

This order puts the verification oracles first. The pure core and the conformance tests come before any code that depends on them.
