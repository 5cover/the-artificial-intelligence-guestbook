# Rehearse database recovery and testimony deletion

Readiness: Draft. Deployment-specific recovery commands are not yet established.

## Inputs

Before launch, a test account and an unpublished test testimony on the not yet open production server; after launch, the journal's real entries ([environments and test data](../specs/environments-and-test-data.md#rehearsals-and-drills)). A backup taken before the erasures, the backup decryption key, the current erase-on-restore list kept outside the backups, an empty restore server, and the deletion inventory.

## Steps

1. Before launch only: withdraw the test testimony and close the test account through the normal workflow. Check the outcome against every applicable place in the [deletion inventory](../specs/deletion-lifecycle.md#inventory-of-places), including places outside the project's control where removal cannot be guaranteed.
2. Restore the backup onto a temporary machine, never onto production. Before making the restored service available, rerun the deletion job for every ID on the erase-on-restore list.
3. Verify that no withdrawn testimony or closed account has reappeared. Check the live and restored outputs that the deletion specification requires, including the tombstone, search, caches, static renderings, withdrawal list and next edition build.
4. Record the deletion checks, restore result and elapsed time in `docs/operations/`.

## Outputs and success

The backup restores successfully, erase-on-restore prevents withdrawn data from reappearing, and every applicable place in the deletion inventory has a recorded result. The drill is also required before launch. Discard the temporary machine afterwards.

## Sources

[Deletion lifecycle](../specs/deletion-lifecycle.md#inventory-of-places), [testimony withdrawal procedure](../specs/deletion-lifecycle.md#testimony-withdrawal-procedure), [backups](../specs/deletion-lifecycle.md#backups), and [testing and drills](../specs/deletion-lifecycle.md#testing-and-drills); [ADR 0015](../decisions/0015-backups-and-transactional-email.md).
