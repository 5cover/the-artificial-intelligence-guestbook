# The Artificial Intelligence Guestbook

A human time capsule of the AI era. The archive is the primary deliverable; the web application is a replaceable front end ([ADR 0006](docs/decisions/0006-archive-first-replaceable-application.md)). Start with the [documentation index](docs/README.md).

## Specifications and progress

The repository is the source of truth for the product: the [constitution](docs/constitution/README.md), accepted [decisions](docs/README.md#decisions), [specifications](docs/README.md#specifications), [decision queue](docs/proposals/README.md#decision-queue) and [delivery roadmap](docs/roadmap.md). The roadmap keeps deliberately deferred capabilities with the event that would justify reconsidering them. These documents describe what the software must do, not how far implementation has progressed.

The public [GitHub Project](https://github.com/users/5cover/projects/23) shows current progress on substantial, executable deliverables. Add an issue and Project item when work needs more than the current work session, a handoff, or an external dependency, and give it a concrete completion condition linked to the governing document. Do not create a card for an immediately completed task, a specification correction, a decision, or a deferred possibility. A legal text, operational procedure or context page may still be a tracked deliverable when its completion is a launch gate; its content remains in the repository.

On the board, **In Progress** means actively being worked on, **Ready** means actionable next work, **Pending** means blocked by a named dependency, and **Idea** is a candidate executable deliverable that is not ready to start. Close completed issues and mark them **Done**; archive completed cards to keep the active view focused while retaining their history. Close a capability deferred out of the first release as not planned for now, link its roadmap trigger, and archive its card. Reopen or create executable work only when that trigger occurs. Do not copy specifications into issue descriptions or maintain a second progress report in `docs/`.

For lower maintenance, enable the Project's built-in [closed-issue to Done workflow](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-built-in-automations) and [automatic archiving](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/archiving-items-automatically) for completed items after a short delay. Do not automatically add every repository issue: decisions, specification edits and immediately completed work are outside the active board. Until these workflows are enabled, update issue and Project state together when work changes state.

## Running it locally

Start with the [local development guide](docs/operations/local-development.md) to create the database, configure `.env`, install dependencies, run the tests and start Django. The same project commands work across platforms; the prototype has no separate build step.

If you need to install the tools on Windows without administrator rights, start with the [Windows setup guide](docs/operations/local-development-windows.md), then return to the general guide.

## Invariants

Cross-component invariants have stable IDs in [the invariant registry](docs/specs/invariants.md). Code and tests cite them, so a rule can be found from its test. The registry's consistency check is specified there and not yet implemented.

## Operations commands

These run by hand for now. Scheduling them belongs to the deployment work.

```text
uv run python app/manage.py purge_expired
uv run python app/manage.py erase_on_restore
uv run python app/manage.py export_edition 2027.0 <directory>
```

- `purge_expired` deletes sign-in links and rate-limit counters older than 24 hours (retention schedule, rows 1 and 19).
- `erase_on_restore` replays the erase-on-restore journal state into a restored database before access reopens: erased targets, restrictions in force and the public-ID high-water mark ([deletion lifecycle, backups](docs/specs/deletion-lifecycle.md#backups)). The journal design is not implemented yet.
- `export_edition` writes an unsigned edition bag inside `<directory>`. It refuses to run before the cutoff of its period, and while a testimony of the period has a pending revision. Signing and compression happen on the custodian's machine (archive format, section 9).

## Licences

- Application code, templates and CSS: MIT ([LICENSE](LICENSE)).
- Documentation in `docs/`, including the plan, the constitution, context documents and reference records: CC BY 4.0 ([LICENSE-docs](LICENSE-docs)).
- Testimonies, project translations of testimonies, and each edition as a compilation (including the database right): CC BY 4.0 ([ADR 0009](docs/decisions/0009-testimony-licensing.md), [ADR 0016](docs/decisions/0016-project-licensing.md)).
- The name "The Artificial Intelligence Guestbook" and any logo or illustration are not licensed for use as identifiers of another project.
