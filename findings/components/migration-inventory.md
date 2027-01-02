# Database migration baseline

{read: ../../app/core/migrations/; ../../app/archive_service/migrations/; ../../app/privacy_service/migrations/; ../../app/recovery_service/migrations/}
The application has a fresh migration baseline for its current prototype schema. Django-generated model migrations are separate from custom operations for composite references, public views, recovery sequences and the revision-floor table, and initial edition-gate creation. The owner confirmed that the local prototype database contents are disposable.

{verified: fresh isolated PostgreSQL databases; catalog comparison; Django makemigrations --check --dry-run}
Fresh databases built from the preceding migration chain and the new baseline had matching columns, defaults, comments, constraints, indexes, views, sequences and noninternal triggers. Both initialized the edition gate. Django detected no missing model migrations. This comparison does not establish a production upgrade path, deployed permissions, recovery readiness or the provenance of any persistent archival artifacts.

{inferred: current migration baseline and deployment boundary (read)}
The fresh baseline does not provide an upgrade path for databases with the previous prototype migration history. Before introducing persistent data, rehearse any applicable deployment or forward migration, preserve required data and artifacts, and coordinate old and new writers. Do not treat isolated test results as evidence of a safe production rollout.
