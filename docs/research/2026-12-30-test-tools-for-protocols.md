# Testing tools for the lifecycle and recovery protocols

Date: 2026-12-30

Question: which tools can check the withdrawal, edition and recovery protocols with property-based, model-based and import-boundary tests, and which of these are idiomatic in the project's Python and Django stack?

Sources:

- Hypothesis stateful testing documentation, <https://hypothesis.readthedocs.io/en/latest/stateful.html>, fetched 2026-12-30.
- Import Linter documentation, <https://import-linter.readthedocs.io/en/stable/>, fetched 2026-12-30.
- Package versions as resolved by `uv add --dev` on 2026-12-30: `hypothesis` 6.179.0 and `import-linter` 2.18, with its dependency `grimp` 3.21.

## Findings

1. Property-based testing. Hypothesis generates inputs for `@given` tests. It is the Python standard for this technique and needs no separate runner beyond pytest.
2. Model-based testing. Hypothesis's `RuleBasedStateMachine` generates sequences of rules, and `invariant` checks a property after every step. The documentation's own example compares a real database with a simplified in-memory model, which is the pattern the study recommends for the pure core against the ORM adapter (T2). `initialize` runs a setup step once, `precondition` skips inapplicable rules, and `Bundle` carries values between rules. The documentation notes that a plain `@given` test may be enough for simpler cases.
3. Import boundaries. Import Linter checks imports against contracts in an `.importlinter` file. Contract types are forbidden, layers, independence, protected, private, acyclic siblings and custom. It runs as `lint-imports`. It can enforce that the pure core imports no Django module, as AGENTS.md requires.
4. Not idiomatic here. TLA+ is outside the Python toolchain and needs its own model checker. The study judged it unjustified for the first release (D7).

## Status in the repository

`hypothesis` and `import-linter` are added to the development group of `pyproject.toml`, with `uv.lock` updated. No test or contract is written yet. The first contract (the core imports no Django) and the first stateful test (the withdrawal state machine) are the next steps and belong to the implementation work, not to this note.

## Inference

Expected: Hypothesis stateful tests and Import Linter contracts fit the study's model-based and import-boundary recommendations. Their cost is one development dependency each.
