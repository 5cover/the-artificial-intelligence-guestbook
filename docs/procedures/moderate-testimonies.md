# Moderate testimonies

## Inputs

A submission, revision, or report; the testimony and its retained revisions; the [publishing rules](../legal/publishing-rules.md). For suspected illegal content, follow the [illegal-content protocol](../operations/illegal-content.md).

## Steps

1. Connect to the [private back office](operate-back-office.md), open the case and inspect the exact candidate revision and any safe approved baseline. Check the content and the applicable rule. Identify whether the problem affects a pending revision only, a public or archived revision, or the account itself.
2. Choose the narrowest named action that resolves the problem. Confirm its target revision and public effect. Record the decision and send the affected user the [decision email](../specs/data-model/ModerationRecord.md), including the required statement of reasons. Do not copy the offending content into guidance, notes or email. Check the case state and action outcome before treating the work as complete.
3. If any revision contains a secret, use the purge steps below as well. A return alone does not erase any retained copy.

| Action | Use and effect |
| --- | --- |
| Approve (`approve`) | Accept the reviewed revision for publication and edition use. |
| Return (`return`) | Ask the contributor to correct the submission or edit. Keep a safe previous public version if there is one. |
| Refuse (`refuse`) | Close a never-published submission after review. Clear its content under the retention rules; assign no public ID or tombstone. |
| Return and hide (`return-and-hide`) | Hide a previously published testimony that has no safe version to show. It stays in `awaiting-edit` until a correction is approved or the testimony is withdrawn. |
| Remove (`remove`) | Withdraw the testimony under the [deletion lifecycle](../specs/deletion-lifecycle.md), rather than rewrite it. |
| Quarantine (`quarantine`) | Start a legal hold under the illegal-content protocol. The hold blocks access independently of testimony state. |
| Lift hold (`lift-hold`) | End the hold when permitted. Apply the case outcome and any pending erasure before reopening access. |
| Restrict account (`restrict-account`) | Start an account restriction when justified under the publishing rules. |
| Lift restriction (`lift-restriction`) | End an account restriction. |
| Purge exposed revisions (`purge-revisions`) | Record a separate erasure operation. It does not replace the review decision or authorize a moderator rewrite. |

### A testimony contains a secret

1. Stop serving affected content immediately. Use a known-safe revision where permitted; otherwise hide the testimony for correction. Suppress affected previews and diffs. If a legal hold prevents erasure, keep the affected material inaccessible and complete erasure when allowed.
2. Identify all retained affected revisions and copies, not just the latest. Include revision summaries or other fields that repeat the secret, derived output, and hosted editions. Do not put the value in searches that are logged, records, notices or correspondence.
3. Record the affected revision identifiers and scope in the erase-on-restore journal before erasure. Purge affected bodies and any other fields containing the secret without rewriting the contributor's text. Remove affected derived copies and invalidate caches. Remove affected hosted packages from download immediately and schedule a [privacy revision](publish-privacy-revisions.md), even when the testimony itself is not withdrawn. The replacement uses safe approved content or omits the testimony until such content is available.
4. Invite the contributor to edit from a known-safe revision or submit a fresh copy. Tell them to revoke or rotate an exposed credential without repeating it. Review only safe material; do not reconstruct a purged body to produce a diff.

## Outputs and success criteria

The moderation record identifies the action, its reason, the moderator and time. A purge record additionally identifies the affected revisions and erasure scope, never the secret. No affected revision body or field is available through the service, including to reviewers; no affected hosted artifact remains downloadable. The current journal prevents a restore from reintroducing erased copies. Track any outstanding legal hold or edition replacement until resolved.
