# Local development

This guide starts from a clean checkout and a local PostgreSQL server. The commands work from the repository root on any supported platform. Use only synthetic testimonies and local credentials.

## Prerequisites

- Python 3.12 or later and [uv](https://docs.astral.sh/uv/).
- PostgreSQL 17 or later, running locally, with the `psql` client available. Production targets PostgreSQL 18.

If you need to install or start the tools on Windows without administrator rights, follow the [Windows setup guide](local-development-windows.md) first.

## Create the local database

Open `psql` connected to the `postgres` database as your local cluster administrator. For a fresh setup, run the following in that session. The application role is not a superuser; `createdb` lets pytest create its separate test database. `\password` prompts for the new role's password without putting it in your SQL history.

```sql
create role guestbook_admin with login createdb;
\password guestbook_admin
create database guestbook owner guestbook_admin encoding 'UTF8' template template0;
```

Check that the application role can connect. This reports the server version, not the client version.

```text
psql -h 127.0.0.1 -U guestbook_admin -d guestbook -c "show server_version;"
```

## Configure the checkout

Copy [.env.example](../../.env.example) to `.env`, or edit the existing `.env` if you already have one. Set `GUESTBOOK_DB_PASSWORD` to the local application role's password. Remove the `GUESTBOOK_MODERATOR_EMAILS` placeholder or replace it with a comma-separated list of local test addresses. `.env` is ignored by Git.

| Variable | Local configuration |
| --- | --- |
| `GUESTBOOK_DB_PASSWORD` | Password for the local PostgreSQL role. |
| `GUESTBOOK_DB_USER` | Defaults to `guestbook_admin`. |
| `GUESTBOOK_DB_NAME` | Defaults to `guestbook`. |
| `GUESTBOOK_DB_HOST` | Defaults to `127.0.0.1`. |
| `GUESTBOOK_DB_PORT` | Defaults to `5432`. |
| `GUESTBOOK_DEBUG` | Use `1` for local development. |
| `GUESTBOOK_SECRET_KEY` | Required when debug mode is off. |
| `GUESTBOOK_MODERATOR_EMAILS` | Optional comma-separated list of addresses allowed to open `/moderation/`. |
| `GUESTBOOK_PUBLIC_BASE_URL` | Use `http://127.0.0.1:8000` for local links. Tests always use the canonical URL. |
| `GUESTBOOK_ALLOWED_HOSTS` | Defaults to `localhost,127.0.0.1`. |
| `GUESTBOOK_FROM_EMAIL` | Defaults to `contact@theaiguestbook.org`. |
| `GUESTBOOK_EMAIL_BACKEND` | Keep `django.core.mail.backends.console.EmailBackend` so local mail is printed to the terminal. This is also the default. |
| `GUESTBOOK_ERASE_ON_RESTORE_FILE` | Optional path to the off-backup list of testimony IDs to erase again after a restore. Leave unset for normal local development. |

## Install, migrate and test

From the repository root, install the locked Python dependencies, apply migrations to the local database and run pytest. There is no separate application build step.

```text
uv sync --locked
uv run --locked --env-file .env python app/manage.py migrate
uv run --locked --env-file .env pytest
```

## Run the application

```text
uv run --locked --env-file .env python app/manage.py runserver 127.0.0.1:8000
```

Open <http://127.0.0.1:8000/> and check that <http://127.0.0.1:8000/testimonies/> loads. An empty listing is normal on a fresh database. To check sign-in, use an invented address and open the link printed in the terminal.

## Run repository lint checks

```text
uv run --locked ruff check app
uv run --locked ruff format --check app
uv run --locked mypy
uv run --locked mdlint check .
uv run --locked jsonvet fmt --check archive/schema
```

Run `uv run --locked ruff check --fix app` and `uv run --locked ruff format app` to apply Python lint fixes and formatting.

`uv run --locked mypy` runs strict mypy with the Django stubs plugin against `app/`, including tests and migrations, using the test settings module and the project's minimum Python version, 3.12. The current prototype predates this check and has an existing diagnostic baseline; a nonzero result does not by itself establish a runtime defect. The checker does not run the application or its tests.
