# Rehearse database recovery and testimony deletion

Readiness: Draft. Deployment-specific recovery commands are not yet established.

## Inputs

Before launch, a test account and an unpublished test testimony on the not yet open production server; after launch, the journal's real entries ([environments and test data](../specs/environments-and-test-data.md#rehearsals-and-drills)). A backup taken before the erasures, the offline backup decryption key, the current encrypted erase-on-restore journal kept outside the backups, its independent recovery key copy kept separately from the application server, an empty restore server, and the deletion inventory.

## Steps

1. Before launch only: withdraw the test testimony and close the test account through the normal workflow. Check the outcome against every applicable place in the [deletion inventory](../specs/deletion-lifecycle.md#inventory-of-places), including places outside the project's control where removal cannot be guaranteed.
2. Restore the backup onto a temporary machine, never onto production. Independently recover the log, assess its currency using the selected storage and operational evidence and document the limits of that evidence, then reconcile every required record before making the restored service available. Apply established authorized instructions; investigate an ambiguous or incomplete instruction without assuming whether its database action committed. Check that the restored service remains offline while a required instruction is unresolved or the journal is missing, unreadable or known-incomplete.
3. Verify that no withdrawn testimony, closed account, closed illegal-content file or purged secret has reappeared. Check that recorded public IDs and public revision numbers are not reused and that post-backup hiding still applies. For a published withdrawal, check the tombstone, search, public data, withdrawal list and next edition build. For the pre-launch unpublished fixture, check that no public ID, tombstone or withdrawal-list entry was created.
4. Exercise an interrupted external step: inspect its current stage and independent evidence, retain protective blocks, and record the reason for the chosen recovery action. Check separately that a missing, unreadable or known-incomplete log prevents reopening. A current-step marker alone does not prove whether its action completed.
5. Record the deletion checks, restore result and elapsed time in `docs/operations/`, without recording erased content.

## Outputs and success

The backup restores successfully, the reconciled log prevents known erased data from reappearing, and every applicable place in the deletion inventory has a recorded result. The drill is also required before launch. Discard the temporary machine afterwards.

## Sources

[Deletion lifecycle](../specs/deletion-lifecycle.md#inventory-of-places), [testimony withdrawal procedure](../specs/deletion-lifecycle.md#testimony-withdrawal-procedure), [backups](../specs/deletion-lifecycle.md#backups), and [testing and drills](../specs/deletion-lifecycle.md#testing-and-drills); [ADR 0015](../decisions/0015-backups-and-transactional-email.md).
