# Publish privacy revisions of hosted editions

Readiness: Draft. External provider instructions remain unverified.

## Inputs

Verified withdrawal or narrower correction requests and completed secret purges affecting hosted editions, the withdrawal list, affected edition packages and registry, and the archive build and offline signing tools.

## Steps

1. Open the affected case in the [back office](../specs/back-office.md) and disable every hosted affected download immediately, including for a narrower correction. Confirm the registry marks it unavailable. A replacement can be batched only while exposure stays blocked and the request deadline remains met.
2. Build each affected edition's next privacy revision from its frozen records under the [archive format](../specs/archive-format.md#privacy-revisions), changing only authorized records and their derived renderings. For withdrawals, include tombstones and the updated withdrawal list. For a narrower correction or secret purge, use a safe approved replacement or omission without a withdrawal tombstone. Set the supersession metadata and put only the fixed reason and aggregate change counts in the changelog.
3. Validate, package and sign the revision using the archive format. Publish the replacement, update the registry and replace the project copies. Remove the superseded download from hosting while retaining its registry entry and digests. Follow the deletion lifecycle for mirror notification.

## Outputs and success

Unsafe downloads were blocked immediately. The affected editions have verified, published privacy revisions within the applicable request deadline. Project copies are replaced, superseded downloads are removed, and the registry retains their identities and digests. The case history shows the action, result and any unfinished mirror notification.

## Sources

[Deletion lifecycle](../specs/deletion-lifecycle.md#privacy-revisions-of-editions) and [withdrawal list and mirrors](../specs/deletion-lifecycle.md#withdrawal-list-and-mirrors); [archive format](../specs/archive-format.md#integrity-and-signature) and [privacy revisions](../specs/archive-format.md#privacy-revisions).
