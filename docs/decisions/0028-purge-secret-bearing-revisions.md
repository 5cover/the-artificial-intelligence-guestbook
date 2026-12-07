# 0028. Purge secret-bearing revisions separately from the review decision

Status: Accepted (2026-12-07)

Issue: #24

## Context

Returning a testimony for correction does not remove a secret from pending, returned or previously approved copies. A later diff could reveal it again.

## Decision

Purge all affected retained revision bodies and fields, not just the latest version. Record the purge separately from the moderation decision and replay it on restore. Do not rewrite the contributor's text or copy the secret into records. Honor active legal holds while blocking access. Follow the [moderation procedure](../procedures/moderate-testimonies.md).

## Consequences

The contributor corrects the testimony from safe material. If there is no safe approved revision, a previously published testimony stays hidden until a correction is approved. Affected hosted packages are taken down pending privacy revision. The prototype is unchanged during this design pass.
