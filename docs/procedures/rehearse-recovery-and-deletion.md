# Rehearse database recovery and testimony deletion

Status: Draft (2026-11-28). Based on repository specifications; deployment-specific commands are not yet established.

## Inputs

A production test testimony, a backup that contains it, the backup decryption key, the current erase-on-restore list kept outside the backups, an empty restore server, and the deletion inventory.

## Steps

1. Withdraw the test testimony on production through the normal workflow. Check the outcome against every applicable place in the [deletion inventory](../specs/deletion-lifecycle.md#2-inventory-of-places), including places outside the project's control where removal cannot be guaranteed.
2. Restore the backup into the empty server. Before making the restored service available, rerun the deletion job for every ID on the erase-on-restore list.
3. Verify that the test testimony has not reappeared. Check the live and restored outputs that the deletion specification requires, including the tombstone, search, caches, static renderings, withdrawal list and next edition build.
4. Record the deletion checks, restore result and elapsed time in `docs/operations/`.

## Outputs and success

The backup restores successfully, erase-on-restore prevents withdrawn data from reappearing, and every applicable place in the deletion inventory has a recorded result. The drill is also required before launch.

## Sources

[Deletion lifecycle](../specs/deletion-lifecycle.md), sections 2, 3, 6 and 7; [ADR 0015](../decisions/0015-backups-and-transactional-email.md).
