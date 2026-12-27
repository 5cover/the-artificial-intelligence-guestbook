# AGENTS.md

Conventions for anyone, human or AI agent, working on The Artificial Intelligence Guestbook.

**Keep this file current.** When a convention changes, a new one emerges, or a section below becomes inaccurate, update this file in the same commit as the change that caused it. A stale AGENTS.md is a bug.

## What this project is

A public archive of first-person testimonies about living through the AI era: "A human time capsule of the AI era." The founding requirements are in [docs/plans/main.md](docs/plans/main.md). The authoritative principles derived from it are in [docs/constitution/](docs/constitution/).

The archive is the primary deliverable, not the website. The web application is an operational front end that must remain replaceable ([ADR 0006](docs/decisions/0006-archive-first-replaceable-application.md)).

Operator and publisher: Raphaël Bardini, a private individual in France. GDPR applies to everything.

## Design and delivery workflow

Read the [README's specifications and progress guidance](README.md#specifications-and-progress) and the [public Project](https://github.com/users/5cover/projects/23) for current work before starting. The repository holds binding decisions and specifications; the Project holds progress on substantial executable deliverables. If Project access is unavailable, inspect the linked issues and say that board status could not be verified. Do not infer requirements from issue descriptions when they conflict with the repository.

Use this sequence for the current design pass:

1. Make outstanding product and architecture decisions explicit and close them before moving on. Keep setup, tooling and visual presentation separate from product behavior and architecture.
2. Audit the specifications independently of the prototype for soundness, including security, privacy, gaps and contradictions. Surface any decisions the audit reopens.
3. Make the existing prototype reproducibly runnable and document how to run it.
4. Audit the prototype against the settled specifications and decide what to retain, change or replace.

Treat `app/` as an interpretation to evaluate, not a source of requirements. The earlier prototype handoff is in Git history, not the current work order. Model the domain and archive contracts independently of the database. Keep business rules free of Django ORM and SQL concerns; PostgreSQL is the operational persistence adapter, not the definition of the domain.

## Development

- The Django project is in `app/` (settings in `app/guestbook/`, one Django app per domain area). Tests sit beside each app in `app/<app>/tests/` and require PostgreSQL 17 or later. Production targets PostgreSQL 18.
- Commands: `uv run --locked pytest`, `uv run --locked mypy`, `uv run --locked ruff check app`, `uv run --locked ruff format --check app`, `uv run --locked mdlint check .` and `uv run --locked jsonvet fmt --check archive/schema`. Run both Ruff checks and pytest before each Python commit. The prototype's existing type-check baseline is not yet clean.
- Every Django model field carries a classification and a conceptual type in its `db_comment`, for example `public | markdown(50000)?`. A test fails for any field without one ([data-model field classification](docs/specs/data-model.md#field-classification), rule 2).
- The [local development guide](docs/operations/local-development.md) owns the shared setup, configuration and run commands. Keep Windows-specific installation in the [Windows setup guide](docs/operations/local-development-windows.md). The [README](README.md#running-it-locally) links to both.

## Knowledge lives in the repository

Documentation records the project's current state, binding decisions and specifications, and the knowledge needed to operate and preserve the archive. It is not a transcript of deliberation. Keep durable outcomes in the repository; use version control for history rather than keeping every draft or explored alternative in the live docs.

- Discuss proposals in chat or through the question tool. Do not add or commit proposal documents unless the owner asks for a durable artifact, such as a stabilized RFP.
- List outstanding decisions in the [decision queue](docs/proposals/README.md) with what they block. Keep deferred choices separate, each with a trigger for reopening it; do not list settled implementation work as a decision. Index concluded studies apart from open choices; remove resolved queue items once their outcomes are recorded. Current progress belongs on the Project, not in a second repository status document.
- Record material accepted architecture and policy decisions in ADRs under `docs/decisions/`. Keep rationale and important rejected alternatives only when they explain a current choice. Do not record a recommendation as accepted without the owner's decision. When a later decision fully supersedes an ADR, transfer any surviving rule or rationale to the current document, update incoming references, and remove the obsolete ADR. Keep its number unused; Git retains its history. Amend a partly superseded ADR to describe only its live scope.
- Update the binding specifications when decisions change required behavior. Record durable research findings in `docs/research/`. Issue threads can hold discussion; put the durable outcome in the appropriate document.

The agent working on the project is the primary custodian of the organization of `docs/`: keep the hierarchy coherent, keep [docs/README.md](docs/README.md) indexed, merge or split documents when that helps a future reader, and fix broken internal links. Moving a document requires updating every link to it.

## Documentation hierarchy

| Path                 | Contents                                                                                                                                                                 | Authority                                                       |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------- |
| `docs/plans/main.md` | Founding plan. Requirements source.                                                                                                                                      | Owner                                                           |
| `docs/constitution/` | Short authoritative principles (Phase A).                                                                                                                                | Highest. Changes need explicit owner approval.                  |
| `docs/decisions/`    | Architecture and policy decision records (ADRs).                                                                                                                         | Binding once Accepted.                                          |
| `docs/proposals/`    | Decision queue and concluded, owner-requested studies such as the stack RFP.                                                                                             | Studies are nonbinding; current ADRs and specifications govern. |
| `docs/research/`     | Findings with sources. Dated.                                                                                                                                            | Informative only.                                               |
| `docs/specs/`        | Specifications: archive format, data model, lifecycle, threat model.                                                                                                     | Binding for implementation.                                     |
| `docs/legal/`        | Drafts of privacy notice, register, DPIA, mentions légales, consent texts.                                                                                               | Binding once published.                                         |
| `docs/operations/`   | Service inventory, recurring duties calendar, incident protocols, succession arrangements and procedure results.                                                         | Binding for the custodian.                                      |
| `docs/procedures/`   | How to run recurring duties, respond to events and repeat setups. State inputs, ordered steps, outputs and success criteria. State when any external facts were checked. | Binding when run.                                               |

Keep the [recurring duties calendar](docs/operations/recurring-duties.md) focused on triggers, cadence and links to procedures. Put the sequence and handoffs in the procedure, and update the calendar when its timing or links change.

Precedence when documents conflict: constitution, then accepted ADRs, then specs, then code. A conflict is resolved by amending the lower document or, with owner approval, the higher one. Never resolve it silently in code.

Directories that do not exist yet are created when their first document is written.

### Document conventions

- Every document under `docs/` starts with a title. Use a status or readiness marker only where it changes how the document may be used: ADR lifecycle, concluded studies, incomplete public/legal texts and procedures that cannot yet be run safely. Directory authority and Git history replace repeated acceptance or ratification dates.
- Research documents state their date and sources. Claims without a source are marked as inference.
- ADRs receive increasing four-digit IDs (`NNNN-short-slug.md`) and follow [docs/decisions/template.md](docs/decisions/template.md). Do not renumber survivors to close gaps after an obsolete ADR is removed.
- English is the working language of documentation. Public interface text is French and English.
- Markdown with no hard line wrapping, one paragraph per line. Plain hyphens and straight quotes. No decorative Unicode.

### Markdown

Markdown follows the subset below. `mdlint` checks it locally and in CI ([.github/workflows/markdownlint.yml](.github/workflows/markdownlint.yml)), including offline local links. Its bare-URL rule is disabled because it reports existing inline link destinations as bare URLs; numbered section headings are not automatically checked. Both conventions still apply in review.

- ATX headings (`#`), one top-level heading, first line a heading, no heading levels skipped; descriptive headings without manual section numbers, except numbered ADR titles;
- `-` bullets indented by two spaces; ordered lists numbered `1.`, `2.`, `3.` from 1 in every list. Link to descriptive headings instead of citing section numbers in prose;
- fenced code blocks with backticks and a language (`text` when nothing else applies);
- `*emphasis*` and `**strong**` with asterisks;
- inline links `[text](target)` or autolinks `<https://...>` only; no reference-style links, no bare URLs;
- tables with leading and trailing pipes and one space of padding;
- no inline HTML, no trailing whitespace, no two-space line breaks, no line length limit.
- For open questions, use numbered task lists, so they can be referenced unambiguously later. Remove the Open Questions section once every question is resolved.

Diagrams are written in Mermaid (fenced as `mermaid`), never as text art. Use the diagram type that fits the content, for example `stateDiagram-v2` for states and transitions, `sequenceDiagram` for exchanges, `flowchart` only for flows and architectures; do not reduce everything to a generic flowchart.

JSON schema files are formatted with `uv run --locked jsonvet fmt archive/schema`; append `--check` to check without writing.

Run `uv run --locked mdlint check .` before committing documentation. It checks Markdown style and local link destinations, including heading fragments, without fetching external URLs. `uv run --locked mdlint check --fix .` applies mechanical style fixes. Review what the fixes change: renumbering a list or removing a line break can change meaning. Source tags such as `[S12]` are plain text, so write two of them as `[S1] [S2]`, never `[S1][S2]`, which Markdown reads as a reference link.

## Coding

- Always write lowercase SQL.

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

## Terminology

The individual contribution is a **testimony** everywhere: interface, code, URLs, identifiers and documentation ([ADR 0011](docs/decisions/0011-testimony-in-the-interface.md)). "Voices" and "entry" were earlier wordings and must not reappear. Other terms: "contributor", "archival record", "edition" (public: "time capsule"), "context", "reference shelf".

Public interface copy stays plain: "sign the guestbook", "leave a testimony", "read the guestbook", "time capsule".

"Minor" means a person under 18, the legal sense, as in Loi I&L art. 51 II. The parental-consent threshold is written "under 16" or "16 or over", never "minor" or "adult": the 16-or-over gate does not establish adulthood.

Dated research documents in `docs/research/` keep the wording of their date and are not rewritten for terminology. Data model names should be consistent with [docs/specs/](docs/specs/).

## Tracking

- GitHub Project (public): <https://github.com/users/5cover/projects/23>. The boundary and status meanings are in the [README](README.md#specifications-and-progress).
- Issues live in this repository. Milestones map to plan phases A to G. Labels: `decision`, `research`, `legal`, `ops`, `area:*`, plus the GitHub defaults. Historical decision and specification issues remain as records but are archived from the active Project view.
- Create an issue and Project item only for a substantial executable deliverable that spans the current session, needs a handoff, or has an external dependency. Complete small tasks directly. Record specification changes, decisions and deferred possibilities in the appropriate repository documents, not as current-progress cards. An unfinished public/legal text, operational procedure or context page can be a tracked deliverable when it is a separate release gate.
- `Idea` is an unready executable candidate; `Ready` is actionable; `In Progress` means work is actively happening; `Pending` has a named blocker; `Done` is completed; `Nope` means deliberately not doing the issue's work. Do not use `In Progress` for a phase-wide backlog. Link each item to its governing document and state its concrete completion condition without duplicating the specification.
- When starting tracked work, set the item to `In Progress`. When it is complete, close the issue, set `Done` and archive the card. When deferring a capability, record its trigger in the roadmap or decision queue, close the issue as not planned for now, and archive its card. Reopen it only when the trigger occurs. Keep issue and Project state consistent at each transition; do not create an issue merely to record work that is already complete.
- The `gh` CLI is used for project operations. Project node ID: `PVT_kwHOAmiDks4Brvf4`. Status field ID: `PVTSSF_lAHOAmiDks4Brvf4zhqAwAU`.
- Set board statuses with `./scripts/set-project-status.ps1 -Status 'In Progress' -Issue 13, 14` (PowerShell). It retries the transient GitHub API failures that are common here.

## Commits

- Conventional Commits (`docs:`, `feat:`, `fix:`, `chore:`...) with descriptive bodies. Reference issues (`Refs #2`, `Closes #2`).
- Commit on the current branch. No branching workflow has been defined yet; ask the owner before creating one.
- Plan files in the repository are committed alongside the work they describe.
- Never commit secrets. `.env` is ignored and must stay ignored.
- Do not push anything unless explicitly asked.
- Fix a typo, a lint failure or another small mistake in an unpushed commit by amending that commit (`git commit --amend`, or a soft reset and amend when it is not the last one), not with a separate commit. A separate commit is for a change of substance. Pushed commits are never rewritten.

## Product guardrails

Before adding a feature, apply the test in [founding plan: Product principle for future decisions](docs/plans/main.md#product-principle-for-future-decisions): does it make it easier to preserve, understand, discover or responsibly maintain human testimony? The scarce resource is custodial attention. The MVP has no comments, likes, follows, messaging, feeds, rankings or profiles ([No social network](docs/plans/main.md#no-social-network); [MVP exclusions](docs/plans/main.md#what-is-explicitly-not-required-for-the-mvp)).

## /ignore/

Use project directory /ignore/ in place of system temp directories for throwaway scripts and spikes, saved command output, and other transient files or bespoke one-time work. Everything in it is gitignored. Create the directory if it doesn't exist. Keep the files organized into task-based subdirectories to avoid conflicts. Do not remove anything you haven't created. Rationale: observable behavior and robustness.

## Python

Respect the Zen:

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
