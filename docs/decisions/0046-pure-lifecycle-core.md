# 0046. The lifecycle is a pure core behind the persistence adapter

Status: Accepted (2026-12-30)

Issue: none

## Context

The candidate lifecycle is one tall component: publication, consent gates, hiding, holds, moderation decisions and public identifiers must change together ([decomposition study](../../findings/architecture/README.md)). [AGENTS.md](../../AGENTS.md) requires business rules to stay free of the Django ORM and SQL. Keeping the rules in the ORM would couple them to one persistence technology, and a pure core is a second representation of the same facts. Two representations can diverge, so the choice has a cost that must be controlled by tests.

## Decision

1. The lifecycle rules are implemented in a pure core: the candidate lifecycle, moderation decisions, consent gates, publication, hiding, holds, deferred effects and the erase plan. The core imports no framework and no database module.
2. The core takes plain, typed snapshots of the facts it needs and returns a write set and a list of effects. It does not query the database.
3. The snapshot types are plain frozen dataclasses. Django models are not used as snapshot types, because importing them requires configured settings and the ORM.
4. The persistence adapter, built on Django models, maps rows to snapshots, takes the locks in the [concurrency](../specs/concurrency.md) order, and applies the write set.
5. Agreement between the core and the adapter is tested with model-based tests, which drive both with the same sequence of operations and compare the results. The import boundary is checked with import-linter. [Test tools](../research/2026-12-30-test-tools-for-protocols.md) records the tools.

## Consequences

- The rules can be tested without a database, which keeps the exhaustive state tests fast.
- Each lifecycle type is declared twice, once as a dataclass and once as a model. The model-based tests are what keep the two equal. A type declared in only one of them is a defect.
- The adapter holds no rule. A rule added to the adapter and not to the core is a defect that the model-based tests should expose.
- Revisit if the rules are simplified to the point that the ORM expresses them directly, or if the model-based tests show repeated divergence that cannot be controlled.
