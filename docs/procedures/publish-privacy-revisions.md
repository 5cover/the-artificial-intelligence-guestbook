# Publish privacy revisions of hosted editions

Status: Draft (2026-11-28). Based on repository specifications; no external provider instructions checked.

## Inputs

Verified withdrawal requests awaiting an edition revision, the withdrawal list, affected edition packages and registry, and the archive build and offline signing tools.

## Steps

1. Check whether there are verified requests affecting hosted editions. If there are none, no revision is needed. Batch requests within the [deletion lifecycle](../specs/deletion-lifecycle.md#4-privacy-revisions-of-editions) limits: at most one batch per month and within 30 days of the oldest verified request it includes.
2. Build each affected edition's next privacy revision from the same period under the [archive format](../specs/archive-format.md#10-privacy-revisions). Include tombstones and the updated withdrawal list. Set the supersession metadata and put only the count of removals in the changelog.
   - For a secret purge, follow the [deletion lifecycle](../specs/deletion-lifecycle.md#4-privacy-revisions-of-editions): use safe approved content or omit it, and do not mark it withdrawn unless it was withdrawn.
3. Validate, package and sign the revision using the archive format. Publish the replacement, update the registry and replace the project copies. Remove the superseded download from hosting while retaining its registry entry and digests. Follow the deletion lifecycle for mirror notification.

## Outputs and success

The affected editions have verified, published privacy revisions within the deadline. Project copies are replaced, superseded downloads are removed, and the registry retains their identities and digests.

## Sources

[Deletion lifecycle](../specs/deletion-lifecycle.md), sections 4 and 5; [archive format](../specs/archive-format.md), sections 6 and 10.
