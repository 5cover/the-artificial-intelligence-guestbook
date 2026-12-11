# Publish privacy revisions of hosted editions

Readiness: Draft. External provider instructions remain unverified.

## Inputs

Verified withdrawal requests or completed secret purges affecting hosted editions, the withdrawal list, affected edition packages and registry, and the archive build and offline signing tools.

## Steps

1. Check whether there are verified withdrawal requests or completed secret purges affecting hosted editions. If there are none, no revision is needed. For withdrawals, batch requests within the [deletion lifecycle](../specs/deletion-lifecycle.md#privacy-revisions-of-editions) limits: at most one batch per month and within 30 days of the oldest verified request it includes. A secret purge disables affected downloads immediately; do not wait for that batching window before suppressing access. Schedule its replacement revision as soon as safe content or an omission is ready.
2. Build each affected edition's next privacy revision from the same period under the [archive format](../specs/archive-format.md#privacy-revisions). For withdrawals, include tombstones and the updated withdrawal list. Set the supersession metadata and put only the count of removals in the changelog.
   - For a secret purge, follow the [deletion lifecycle](../specs/deletion-lifecycle.md#privacy-revisions-of-editions): use safe approved content or omit it, and do not mark it withdrawn or add a tombstone unless it was withdrawn.
3. Validate, package and sign the revision using the archive format. Publish the replacement, update the registry and replace the project copies. Remove the superseded download from hosting while retaining its registry entry and digests. Follow the deletion lifecycle for mirror notification.

## Outputs and success

The affected editions have verified, published privacy revisions within the deadline. Project copies are replaced, superseded downloads are removed, and the registry retains their identities and digests.

## Sources

[Deletion lifecycle](../specs/deletion-lifecycle.md#privacy-revisions-of-editions) and [withdrawal list and mirrors](../specs/deletion-lifecycle.md#withdrawal-list-and-mirrors); [archive format](../specs/archive-format.md#integrity-and-signature) and [privacy revisions](../specs/archive-format.md#privacy-revisions).
