# Existing database migration inventory

## Scope and evidence

{verified: pg_dump --format=custom using the configured local database; pg_restore --list; pg_restore --data-only}
The configured database was copied without applying migrations into `ignore/migration-inventory/existing.dump`. The directory has mode 700 and the dump has mode 600. PostgreSQL and pg_dump both reported version 17.12. The dump is a local working copy, not evidence of an independently protected backup or a successful restore. It may contain sensitive data and must not be committed.

{verified: pg_restore --data-only --table=django_migrations --file=-}
The copy contains 12 migration records from an earlier application structure, including `testimonies` and `moderation`. It records `reports.0001_initial` but not `core.0018_same_testimony_references`. The current `makemigrations --check --dry-run` rejects that history because the current reports migration depends on that absent core migration. The old and current migration names alone do not prove which historical code generated the database or how to transform its records safely.

{verified: pg_restore --data-only and counts of COPY rows}
The copy contains two account rows, three magic links, seven rate-limit rows, one moderation record, one testimony, one revision, one consent record and one session. Notice and withdrawal-request tables are empty. These counts do not classify the data as synthetic, establish ownership, or assess its content. No row contents are included here.

{verified: schema-only pg_restore and a value-redacting check of the copied testimony row}
The legacy testimony table constrains public identifiers to eight characters from a non-decimal alphabet. Its single testimony has a public identifier, and that identifier does not match the current canonical positive-decimal syntax. The identifier itself was not printed. Preserving that identifier in the current public route is not a mechanical migration under the current identifier rules; whether the record represents synthetic prototype data or an actual persistent citation remains unestablished.

{verified: uv run --locked --env-file .env pytest -x --tb=short}
The fresh pytest database passed the application suite before this inventory. That result does not establish a safe migration from this existing history.

## Boundary

{inferred: copied migration records and current migration graph (verified)}
Do not reset, fake migration history, or overwrite this database to make the current graph pass. A repair requires comparing the historical schema and data to the current contracts, a concrete transformation and rollback plan, a rehearsal on a separate restored copy, and owner approval as required by the reconciliation plan. No restore rehearsal or persistent database change was performed in this inventory.
