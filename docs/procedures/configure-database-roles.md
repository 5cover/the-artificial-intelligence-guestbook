# Configure database roles

Readiness: Draft. The commands below describe the intended grants but have not been rehearsed with separate production-like roles. Do not rely on this procedure as evidence that the role boundary works until the checks and a denial test have been run against the actual deployment.

## Inputs

A dedicated PostgreSQL database, an owner or migration role, and three distinct login roles: the public application writer, the public projection reader and the private moderator. Store passwords outside the repository and shell history. The owner role runs migrations; neither application login owns the database, schema, tables or sequences, and neither inherits the owner role. The moderator listener uses its own secret key and database login; the public process must not receive those credentials.

## Intended grants and verification

1. Apply migrations with the owner role. The migration role owns the resulting objects. Grant schema usage to each application login. Grant the ordinary writer the table and sequence privileges needed by the application, except for the moderator credential, recovery-code and private-session tables. On `core_identificationrecord`, grant only `insert` and the identity sequence's `usage`, not `select`, `update` or `delete`. Do not grant the ordinary writer membership in a privileged role. The moderator role needs ordinary domain privileges as well as read and write access to its three private tables and their sequences.
2. Grant the projection reader `select` only on `archive_public_testimony`, `archive_public_timeline`, `archive_public_withdrawn` and `archive_public_withdrawal_editions`; do not grant it source-table, write or moderator-table access. Check inherited and `public` grants as well as grants made directly to each login. Configure `GUESTBOOK_PUBLIC_DB_USER` and `GUESTBOOK_PUBLIC_DB_PASSWORD` for that reader.
3. Set `GUESTBOOK_MODERATOR_DB_USER`, `GUESTBOOK_MODERATOR_DB_PASSWORD` and an independent `GUESTBOOK_MODERATOR_SECRET_KEY` only for the private process. Bind its listener to loopback, not a public interface. The socket bind and SSH tunnel are deployment responsibilities, not guarantees supplied by Django settings.
4. From the public process configuration, run `uv run --locked python app/manage.py check_public_reader` and `uv run --locked python app/manage.py check_identification_writer`. From the private process configuration, run `DJANGO_SETTINGS_MODULE=backoffice.settings uv run --locked python app/manage.py check_moderator_boundary`. Each command must exit 0. A failure means the boundary is not established; do not enable collection until it is corrected.
5. Independently attempt a private-table read as each public role and an identification-store read as the writer; each must be denied. Test a synthetic contribution with the writer and verify that its identification evidence is committed through a separately authorized role. Repeat grants and checks after every migration that adds a table or sequence. Schedule `clearsessions` under both public and private settings because their session tables are separate.

## Outputs and limits

Record the checked role names, migration version, command results and denial-test results without recording credentials or identification data. These controls do not restrict the database operator, the migration owner, or a person with access to decrypted backups. They also do not establish that provider storage or restore replay is ready.
