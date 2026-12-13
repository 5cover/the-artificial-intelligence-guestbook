# 0033. Freeze approved content for editions and separate privacy corrections

Status: Accepted (2026-12-13)

Issue: #13, #16, #38

## Context

ADR 0026 made every pending edit of a testimony received before the cutoff block the cumulative annual edition, even when a safe approved version was already public. The archive specification also made a privacy correction depend on rebuilding an entire edition before an unsafe download could be removed.

## Decision

Keep cumulative annual editions and their 31 December receipt cutoff. Record a separate snapshot instant when building the edition. Select each testimony received by the cutoff that is eligible at that instant, using only its latest approved public revision. Pending edits do not block the build. Pending first submissions are absent and may enter a later cumulative edition after approval. Document this coverage plainly in the edition. A rehearsal uses an arbitrary cutoff and snapshot instant and is not published.

An edition build uses a stable snapshot of approved public data. A privacy or safety restriction discovered during build or offline validation stops publication of the affected package. For an already hosted edition, disable affected downloads and update the registry immediately after the authorized decision; do not wait for a replacement. A privacy revision starts from the frozen edition and changes only the authorized testimony records and derived renderings. A whole withdrawal produces a tombstone; a narrower correction or secret purge uses a safe approved replacement or omission without a withdrawal tombstone. Publish the replacement within the applicable request deadline, validate it, and keep superseded digests for verification. A disabled edition stays unavailable until a safe replacement is ready.

The bag contains only intrinsic provenance. Digests of the completed bag and compressed download belong outside it, in the editions registry. Validate canonical records and the final bag separately; do not demand byte-for-byte reproduction of a signed package after metadata changes.

## Consequences

This replaces ADR 0026 item 2 and its backlog consequence. The edition can proceed while ordinary review continues, but the custodian must tell readers what the snapshot includes and follow up on unpublished first submissions. Privacy correction is a separate, traceable release operation, not a fresh selection from the live database.
