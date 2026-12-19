# The Artificial Intelligence Guestbook

A human time capsule of the AI era. The archive is the primary deliverable; the web application is a replaceable front end ([ADR 0006](docs/decisions/0006-archive-first-replaceable-application.md)). Start with the [documentation index](docs/README.md).

## Specifications and progress

The repository is the source of truth for the product: the [constitution](docs/constitution/README.md), accepted [decisions](docs/README.md#decisions), [specifications](docs/README.md#specifications), [decision queue](docs/proposals/README.md#decision-queue) and [delivery roadmap](docs/roadmap.md). The roadmap keeps deliberately deferred capabilities with the event that would justify reconsidering them. These documents describe what the software must do, not how far implementation has progressed.

The public [GitHub Project](https://github.com/users/5cover/projects/23) shows current progress on substantial, executable deliverables. Add an issue and Project item when work needs more than the current work session, a handoff, or an external dependency, and give it a concrete completion condition linked to the governing document. Do not create a card for an immediately completed task, a specification correction, a decision, or a deferred possibility. A legal text, operational procedure or context page may still be a tracked deliverable when its completion is a launch gate; its content remains in the repository.

On the board, **In Progress** means actively being worked on, **Ready** means actionable next work, **Pending** means blocked by a named dependency, and **Idea** is a candidate executable deliverable that is not ready to start. Close completed issues and mark them **Done**; archive completed cards to keep the active view focused while retaining their history. Close a capability deferred out of the first release as not planned for now, link its roadmap trigger, and archive its card. Reopen or create executable work only when that trigger occurs. Do not copy specifications into issue descriptions or maintain a second progress report in `docs/`.

For lower maintenance, enable the Project's built-in [closed-issue to Done workflow](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-built-in-automations) and [automatic archiving](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/archiving-items-automatically) for completed items after a short delay. Do not automatically add every repository issue: decisions, specification edits and immediately completed work are outside the active board. Until these workflows are enabled, update issue and Project state together when work changes state.

## Running it locally

You need Python 3.12 or later, [uv](https://docs.astral.sh/uv/) and PostgreSQL 17 or later. A PostgreSQL 18 setup without administrator rights is recorded in [local development](docs/operations/local-development.md).

Set the database password and a secret key in the environment. Variables may also be kept in a `.env` file, which is ignored by Git, and loaded with `uv run --env-file .env`.

```text
GUESTBOOK_DB_PASSWORD      password of the PostgreSQL user (required)
GUESTBOOK_DB_USER          default guestbook_admin
GUESTBOOK_DB_NAME          default guestbook
GUESTBOOK_DB_HOST          default 127.0.0.1
GUESTBOOK_DB_PORT          default 5432
GUESTBOOK_SECRET_KEY       required unless GUESTBOOK_DEBUG=1
GUESTBOOK_DEBUG            1 for local development only
GUESTBOOK_MODERATOR_EMAILS comma-separated addresses that see the moderation queue
GUESTBOOK_PUBLIC_BASE_URL  base of the links in emails and citations, default https://theaiguestbook.org; use http://127.0.0.1:8000 locally. Tests always use the canonical URL.
GUESTBOOK_ALLOWED_HOSTS    default localhost,127.0.0.1
GUESTBOOK_FROM_EMAIL       default contact@theaiguestbook.org
GUESTBOOK_EMAIL_BACKEND    default console
GUESTBOOK_ERASE_ON_RESTORE_FILE  file listing withdrawn testimony IDs, kept outside database backups (empty by default)
```

Then, from the repository root:

```text
uv run python app/manage.py migrate
uv run python app/manage.py runserver
```

Outgoing email is printed to the console unless `GUESTBOOK_EMAIL_BACKEND` names another backend.

## Creating the database

`createdb -e guestbook -E UTF8 -T template0`

## Operations commands

These run by hand for now. Scheduling them belongs to the deployment work.

```text
uv run python app/manage.py purge_expired
uv run python app/manage.py erase_on_restore
uv run python app/manage.py export_edition 2027.0 <directory>
```

- `purge_expired` deletes sign-in links and rate-limit counters older than 24 hours (retention schedule, rows 1 and 19).
- `erase_on_restore` runs the deletion again for every testimony on the erase-on-restore list (deletion lifecycle, section 6).
- `export_edition` writes an unsigned edition bag inside `<directory>`. It refuses to run before the cutoff of its period, and while a testimony of the period has a pending revision. Signing and compression happen on the custodian's machine (archive format, section 9).

## Tests and linting

```text
pnpm test          # uv run pytest, against PostgreSQL
pnpm lint:py       # ruff check and ruff format --check
pnpm fix:py        # ruff fixes and formatting
pnpm lint:md       # markdownlint
pnpm lint:json     # prettier --check on JSON
```

## Licences

- Application code, templates and CSS: MIT ([LICENSE](LICENSE)).
- Documentation in `docs/`, including the plan, the constitution, context documents and reference records: CC BY 4.0 ([LICENSE-docs](LICENSE-docs)).
- Testimonies, project translations of testimonies, and each edition as a compilation (including the database right): CC BY 4.0 ([ADR 0009](docs/decisions/0009-testimony-licensing.md), [ADR 0016](docs/decisions/0016-project-licensing.md)).
- The name "The Artificial Intelligence Guestbook" and any logo or illustration are not licensed for use as identifiers of another project.
