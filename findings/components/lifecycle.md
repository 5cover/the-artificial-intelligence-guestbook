# Lifecycle pure core review

This independent, bounded assessment compares the lifecycle core and selected persistence paths with [ADR 0046](../../docs/decisions/0046-pure-lifecycle-core.md), the [testimony](../../docs/specs/data-model/Testimony.md), [revision](../../docs/specs/data-model/Revision.md), [consent](../../docs/specs/data-model/ConsentRecord.md), [concurrency](../../docs/specs/concurrency.md), and [invariant](../../docs/specs/invariants.md) specifications. It is not approval to amend those documents or change the implementation. The Project item for auditing the runnable prototype was In Progress when checked.

## Interface and dependencies

[The core](../../app/core/domain.py) imports only `dataclass`. Its public surface is `OperationRefused`, the frozen `CandidateFacts` snapshot, `require_current_candidate`, the frozen `InstallationDecision`, and `decide_installation`. The first decision rejects a non-current or non-pending/non-approved revision, blocked withdrawal, legal hold, withdrawn testimony, or scheduled decision. The second takes scalar revision state, age band, direct and standing parental authority, and contributor hiding, returning three booleans: install, expose, and clear temporary hiding. Neither function queries a database. The result is a decision, not a lifecycle write set or list of effects.

[The ORM operations](../../app/core/operations.py) query the latest revision and withdrawal and moderation records, build `CandidateFacts`, calculate standing authorization, call the core, reserve identifiers through callbacks, render search text, write rows and enqueue moderation messages. [Moderation](../../app/core/moderation.py) and [withdrawal](../../app/privacy_service/operations.py) also write lifecycle state directly. These files depend on Django models and transaction handling. Correctness requires the adapter's reads, transaction boundaries, locks and external reservation callbacks as well as the core's booleans.

## Findings

### High: the required pure lifecycle and its write-set contract are incomplete

ADR 0046 assigns candidate lifecycle, moderation decisions, consent gates, publication, hiding, holds, deferred effects and the erase plan to the core, with typed snapshots in and a write set plus effects out. `domain.py` implements only the two decisions above. For example, `return_candidate` decides whether a published baseline may be hidden and changes the revision, testimony and parental request; `open_hold` decides hold availability and creates the hold; and `_erase_published_payload` clears fields and makes a tombstone. These rules and writes are in ORM modules, not returned by the core. `_install_if_ready` independently decides missing-body refusal, first-publication handling, revision-number reservation and which prior payload to clear. This is a demonstrated architecture gap, not evidence that each resulting operation produces an incorrect outcome.

**Impact:** the requested core cannot independently model or exhaustively test the specified lifecycle or replace the persistence adapter. I3, I5, I8 and I9 depend on behavior outside its interface. Freeze readiness requires completing or explicitly revisiting the binding ADR, not treating the two boolean helpers as the full lifecycle.

### High: lock acquisition does not match the binding order

The concurrency spec orders account, testimony, withdrawal request, revision, consent, parental request, moderation record, operator case, outbox, then edition gate, and requires reads of rows decided on after their locks. `approve_candidate`, `confirm_parental_authorization`, `set_contributor_hiding`, `submit_edit`, and moderation operations take the singleton `EditionGate` lock before testimony, and sometimes before account. Confirmation then reads its parental request with `filter(...).first()` rather than locking it directly; `_current` similarly reads the latest revision and related conditions without explicit row locks. The testimony lock may serialize cooperating lifecycle paths, but that is not the documented lock protocol and does not establish safety against every other writer. The shared gate also serializes these operations across different testimonies, contrary to the spec's stated independence. This finding establishes a code/spec mismatch; it does not demonstrate a deadlock or a race.

**Impact:** the concurrency assumptions underpinning I2 and I25, and interactions with I9 and edition release, cannot be accepted from this review. A change to lock order requires checking all competing paths and the gate's role together; a local rearrangement is not justified by this finding alone.

### High: required core-adapter agreement and boundary checks are not demonstrated

ADR 0046 requires model-based tests running the same operation sequences against the core and adapter, and an import-linter boundary. The repository search for `RuleBasedStateMachine`, `importlinter`, `lint-imports` and `core.domain` in the project configuration and test tree found no lifecycle model-based suite or configured import-linter contract; `pyproject.toml` lists the dependencies. The pure-core test has two example tests: one checks six protective refusals and one checks four under-16 installation combinations. It does not compare the two representations or exercise sequences. The core itself presently imports no framework or database module, but that observed fact is not the prescribed automated boundary.

**Impact:** adapter/core divergence, including rules resident only in the adapter, is not controlled as required by the ADR. No claim is made that the wider suite lacks all publication, parental or race tests; the claim is specifically about the required model-based agreement and boundary checks.

## Coverage and open dependencies

The installation decision's supplied standing-authorization boolean does not itself establish that authorization came from a directly confirmed revision that reached `live_at` on the same testimony, or that it remains valid. `has_standing_authorization` performs those checks through ORM queries, including an earlier revision and a non-null withdrawal hash. Its validity is therefore a contract between caller and core, not a property verified by the core. The core also assumes the caller has already enforced under-16 identity restrictions (I7), candidate-specific consent and appropriate protective blocks. `require_current_candidate` and `decide_installation` can be called separately, so the interface itself does not ensure the stale and protective checks precede installation.

The core decisions do cover the basic conjunction of approval and supplied authority and preserve manual hiding in the examples checked. They do not prove I1 public-read enforcement, the parental confirmation races, durable identifier reservation, external recovery, deletion or actual database lock behavior. The concurrency specification requires two-connection tests in both orders and fault injection between lock acquisitions; this review did not execute those tests or establish their full coverage.

## Check and conclusion

`uv run --locked pytest app/core/tests/test_domain.py -q` exited 0: two pure-core example tests passed. It did not exercise Django persistence, PostgreSQL, actual concurrent connections, external journal effects or built/deployed output. The Project board was read with `gh project item-list 23 --owner 5cover --format json --limit 100`, exit 0; this is bounded by the 100-item limit.

**Freeze readiness:** not ready to freeze as the ADR 0046 lifecycle component. The pure helpers are small and framework-independent, but the specified domain boundary, lock protocol and model-based agreement checks are not established. This assessment does not authorize implementation changes or an ADR amendment.
