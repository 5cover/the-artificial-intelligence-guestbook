---
name: guestbook-implementation
description: Use for application changes, schemas, migrations and development checks.
---

# Implementation

## Development

- The Django project is in `app/` (settings in `app/guestbook/`, one Django app per domain area). Tests sit beside each app in `app/<app>/tests/` and require PostgreSQL 17 or later. Production targets PostgreSQL 18.
- Commands: `uv run --locked pytest`, `uv run --locked mypy`, `uv run --locked ruff check app`, `uv run --locked ruff format --check app`, `uv run --locked mdlint check .`, `uv run --locked jsonvet fmt --check archive/schema` and `uv run --locked python scripts/check_invariants.py`. Run both Ruff checks and pytest before each Python commit.  Django migrations are committed as necessary schema history, an exception to the general exclusion of generated files; format them with Ruff.
- The conceptual model assigns each field a type and an explained [field policy](docs/specs/data-model.md#field-policies). The stale prototype still uses the former classification and type in each Django field's `db_comment`, for example `public | markdown(50000)?`; its existing test checks that legacy format, not policy semantics or enforcement.
- The [local development guide](docs/operations/local-development.md) owns the shared setup, configuration and run commands. Keep Windows-specific installation in the [Windows setup guide](docs/operations/local-development-windows.md). The [README](README.md#running-it-locally) links to both.

## Invariants

Cross-component invariants have stable IDs in the [invariant registry](docs/specs/invariants.md). Cite an ID in code comments, docstrings and tests as `invariant I12`, and in test names as `invariant_i12`. Add new invariants at the end of the registry with the next number. Never renumber, reuse or delete an ID; retire it in place with its reason. Constraints on data model pages are cited by object and number, for example `Testimony constraint 2`. `uv run --locked python scripts/check_invariants.py` checks the registry, the citations and the data model pages; its docstring states the rules.

Locking and transaction choices follow the [concurrency spec](docs/specs/concurrency.md). Do not add application-level locks.

## Causal simplicity and proportionality

Optimize for the ease with which the system can be understood, predicted, modified, and diagnosed.

Keep the causal graph thin: minimize the number of mechanisms, representations, configuration sources, assumptions, and execution paths that must be considered to explain system behavior.

Whenever introducing something new, ask whether it is necessary or merely convenient. Consider its benefit against the additional cognitive, operational, and maintenance costs it introduces.

Prefer a single authoritative mechanism where sufficient. Do not introduce alternative ways to express the same intent without a concrete justification.

Favor explicit behavior and traceable decisions. Do not silently compensate for missing prerequisites or invalid states.

Apply KISS, YAGNI, and proportionality at the system level. Simplicity is not measured by file count, line count, or the absence of particular architectural patterns.

Preserve the conceptual structure of the problem in the implementation. Identify recurring domain decisions, lifecycle guarantees and protocols before distributing behavior across framework components. Keep workflow orchestration visible, but do not require a reader to reconstruct the same policy independently from multiple request handlers. Introduce shared abstractions only when their shared semantics and boundaries are clear.

### Illustrative examples

The following examples illustrate the reasoning behind this convention. They are not blanket prohibitions and must not be mechanically generalized.

- Environment variables: A mandatory environment variable must be supplied explicitly. Providing a fallback introduces another possible source of the effective value and can conceal a configuration error. Fail loudly instead. A default is appropriate when the variable is genuinely optional and the default represents intentional behavior.
- File organization: Splitting a cohesive implementation across multiple files merely to follow a convention increases navigation and context-switching costs. Conversely, splitting responsibilities that are meaningfully independent can improve local reasoning.
- Abstraction: Introducing a generic interface for a single concrete implementation may add indirection without solving an existing problem. An abstraction is justified when it captures a meaningful boundary or reduces overall complexity.
- Alternative interfaces: Supporting multiple ways to express the same configuration or operation introduces additional interpretation, validation, and potentially precedence rules. Such alternatives are justified when they address distinct requirements rather than merely offering interchangeable conveniences.
- Error handling: Silently recovering from an invalid configuration obscures the original failure. Recovering from an anticipated transient network failure, however, may be an explicit and necessary part of the system's intended behavior.
- Dependencies: Adding a dependency for a trivial operation may introduce disproportionate maintenance and operational costs. Adding a well-established dependency for a complex problem may substantially reduce overall complexity and risk.

### Decision criterion

Do not ask whether a mechanism is generally considered good or bad practice. Ask whether it is justified here.

The objective is not to eliminate complexity, but to ensure that every introduced complexity serves a purpose proportional to its cost.

## Coding

Always write lowercase SQL.

In Python, Respect the Zen:

Beautiful is better than ugly.
Explicit is better than implicit.
Simple is better than complex.
Complex is better than complicated.
Flat is better than nested.
Sparse is better than dense.
Readability counts.
Special cases aren't special enough to break the rules.
Although practicality beats purity.
Errors should never pass silently.
Unless explicitly silenced.
In the face of ambiguity, refuse the temptation to guess.
There should be one-- and preferably only one --obvious way to do it.
Although that way may not be obvious at first unless you're Dutch.
Now is better than never.
Although never is often better than _right_ now.
If the implementation is hard to explain, it's a bad idea.
If the implementation is easy to explain, it may be a good idea.
Namespaces are one honking great idea -- let's do more of those!
