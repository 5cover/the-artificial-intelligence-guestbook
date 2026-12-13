# Environments and test data

Which environments exist, where test data comes from, and how test data is kept out of the archive ([ADR 0027](../decisions/0027-environments-and-test-data.md)).

## Environments

| Environment | Where | Data | Email |
| --- | --- | --- | --- |
| Local | The developer's machine and CI | Seed data and test fixtures only | Console or a local mail catcher |
| Production | The VPS ([ADR 0014](../decisions/0014-provisional-vps-ovhcloud.md)) | Real data only, from launch | Transactional provider ([ADR 0015](../decisions/0015-backups-and-transactional-email.md)) |

There is no staging environment. A restore drill uses a temporary restore machine ([Rehearsals and drills](#rehearsals-and-drills)), which is discarded afterwards.

## Separation

1. The environment is set explicitly in configuration. Nothing defaults to production.
2. In production, the seed command, test settings and fake data generators refuse to run.
3. Each environment has its own secrets, database and backup storage. Local environments never hold production credentials.
4. Outside production, email never reaches real addresses.
5. Production data is never copied out of production, even anonymised. Its backups are the only copies, under the backup rules ([ADR 0015](../decisions/0015-backups-and-transactional-email.md)).

## Test data

1. All test data is invented and lives in the repository: a seed command for local use, and fixtures for automated tests.
2. The seed data is deterministic. Running it twice on an empty database gives the same result.
3. It covers at least: every testimony state (submitted, published, awaiting edit, withdrawn); a testimony under legal hold; a restricted account; identification records from a closed account and from content operations; a contributor under 16 with parental consent; an approved first submission awaiting parental confirmation; pending revisions; and testimonies received in several edition years, including on and around 31 December.
4. Fixtures set `received_at` and other instants explicitly, so that edition selection can be tested at any cutoff.

## Rehearsals and drills

1. A rehearsal runs the archive builder at a chosen cutoff and validates the result ([archive format](archive-format.md#building-and-validating)). It runs locally on seed data, before launch and after any change to the builder. Before each real edition, a rehearsal may also be run on production to check the real data. Rehearsal output is never published, served or registered, and is deleted once checked ([ADR 0026](../decisions/0026-cumulative-editions-and-rehearsal-cutoff.md), item 6).
2. The restore drill runs on the real infrastructure: real backups, the real journal and keys, restored onto a temporary machine. Production itself is never modified by the drill ([deletion lifecycle](deletion-lifecycle.md#testing-and-drills)).
3. Before launch, the drill uses a test account and an unpublished test testimony on the production server, which is not yet open. Both are withdrawn or closed during the drill, so that the journal has entries to replay. Because the testimony was never published, the drill must not create a public ID, tombstone or withdrawal-list entry for it.
4. After launch, the drill uses the journal's real entries and no test data.

## Launch reset

Before the production service opens to the public:

1. Empty the production database.
2. Keep pre-launch locked backups isolated and inaccessible until their normal expiry. Do not remove recovery instructions while any such backup is restorable. If the backup configuration cannot isolate this test data safely, finish the drill before the lock window and wait for expiry before public collection.
3. Check that no seed or test data remains in the live database, that restoration cannot expose it, and that the first public ID will be assigned to a real testimony.

From then on, production holds real data only.
