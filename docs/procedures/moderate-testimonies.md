# Moderate testimonies

## Inputs

A submission, revision, or report; the testimony and its retained revisions; the [publishing rules](../legal/publishing-rules.md). For suspected illegal content, follow the [illegal-content protocol](../operations/illegal-content.md).

## Steps

1. Connect to the [private back office](operate-back-office.md), open the case and inspect the exact candidate revision and any safe approved baseline. Check the content and the applicable rule. Identify whether the problem affects a pending revision only, a public or archived revision, or the account itself.
2. Choose the narrowest named action that resolves the problem. Confirm its target revision and public effect. Record the decision and send the affected user the [decision email](../specs/data-model/ModerationRecord.md), including the required statement of reasons. Do not copy the offending content into guidance, notes or email. Check the case state and action outcome before treating the work as complete.
3. If any revision contains a secret, use the purge steps below as well. A return alone does not erase any retained copy.

Action|Use when|Effect
-|-|-
Approve (`approve`)|The candidate meets the publishing rules, or a testimony was hidden by mistake (for example after an unfounded impersonation report) and its retained safe approved revision can be restored.|Installs the current candidate if required consent is in place; public access still depends on access blocks. A candidate needing direct parental confirmation is not reviewable before confirmation.
Return (`return`)|A candidate has a correctable problem. The ordinary outcome.|At once. A safe approved version stays public only if otherwise eligible.
Unreviewable (`unreviewable`)|The custodian cannot assess the candidate safely even with [local translation](#reviewing-a-language-you-cannot-read). Not a sanction; cites no rule.|A never-published submission leaves the queue and is deleted when the deferred effect falls due; an edit is returned without changing access to the prior approved version.
Return and hide (`return-and-hide`)|The published version itself has a correctable problem, or a plausible report needs checking.|Hides at once in `awaiting-edit` until a correction is approved or the testimony is withdrawn.
Refuse (`refuse`)|A never-published submission that no correction can make publishable: spam, advertising, not a testimony, or content whose purpose breaks a rule.|Leaves the queue at once; erase promptly under the erase order and recovery-log rules, subject to a legal hold or preservation duty. No public ID or tombstone is created.
Remove (`remove`)|A legal obligation to delete published content (a court decision, an authority's order, or disposal under the illegal-content protocol), or a published testimony whose whole substance breaks a rule so that no correction can fix it.|Hides at once; withdrawn under the [deletion lifecycle](../specs/deletion-lifecycle.md) when the deferred effect falls due, or at once when the protocol authorizes disposal.
Quarantine (`quarantine`)|Only under the illegal-content protocol.|Starts a legal hold, which blocks access independently of testimony state.
Lift hold (`lift-hold`)|Only under the illegal-content protocol.|Ends the hold. Apply the case outcome and any pending erasure before reopening access.
Restrict account (`restrict-account`)|Repeated violations of the publishing rules, or spam.|Starts an account restriction.
Lift restriction (`lift-restriction`)|The restriction is no longer justified, or a review upholds the contributor.|Ends an account restriction.
Purge exposed revisions (`purge-revisions`)|A secret or credential in any retained revision.|A separate erasure at once. It does not replace the review decision or authorize a moderator rewrite.

These are the ordinary uses. An unusual case may need judgment: choose the least intrusive decision that resolves it and record why in the private note.

For a [conflicting age declaration](../specs/data-model/Testimony.md#conflicting-age-declaration), the previous revision is already private. Check the conflicting declaration with the contributor without asking for identity documents. If the earlier consent remains valid and no correction is needed, explicitly approve that retained revision to restore it. Otherwise keep it private and review an authorized replacement. Assess any affected hosted edition separately through the [privacy revision procedure](publish-privacy-revisions.md).

### Reviewing a language you cannot read

Not reading a language is never a reason to refuse ([ADR 0041](../decisions/0041-review-unfamiliar-languages-locally.md)). Translate locally, on your own machine, and never with an online service. The translation informs your judgment only: do not store, quote or send it.

1. **Firefox's built-in page translation**, first choice. It translates the back-office page in place with Mozilla's Bergamot engine (MPL-2.0), so the text is copied into no other program. [Mozilla's model registry](https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data/db/models.json) lists Simplified and Traditional Chinese to English, and models for Japanese, Korean, Russian, Hindi and Arabic (checked 2026-12-13).
2. **[Argos Translate](https://pypi.org/project/argostranslate/)**, for a language Firefox lacks: MIT, offline, version 1.11.0 (checked 2026-12-13), one model package per language pair. It needs Python and pasting the text into a local program, so it is not permitted for items under the illegal-content protocol.
3. **A local open-weight model** through [Ollama](https://github.com/ollama/ollama) (MIT), such as a [Qwen3](https://github.com/QwenLM/Qwen3) model (Apache-2.0; checked 2026-12-13), for hard cases. Use local models only, never Ollama's cloud service. Do not use NLLB-200, which is licensed CC BY-NC 4.0.

Before relying on a tool, and after each update, check that it is local: once its models are downloaded, disconnect the network and translate a test page that contains no testimony. If translation still works, it runs on your machine. Mozilla's own statement could not be retrieved when this procedure was written, so this check replaces trusting it. Also check once that Firefox translates a page served from `127.0.0.1`.

If no tool gives a translation reliable enough to apply the publishing rules, close the candidate as `unreviewable`.

### A review request arrives

1. A review request usually arrives as a reply to a decision email. Register it in the back office as an `appeal` case against the decision on the same day it is read. Registering it suspends any scheduled unreviewable closure or removal ([deferred effects](../specs/data-model/ModerationRecord.md#deferred-effects)).
2. Review the decision with the request's explanation, never on the same day as the original decision. For an ordinary refusal, ask the contributor to provide the text again in the reply if it has been erased and is needed for substantive reconsideration; do not reconstruct it. A restricted account can still ask for review without making a new submission.
3. For a scheduled unreviewable closure or removal, close the case with **cancel** when the request is upheld or the decision was a mistake, which returns the item to review, or with **apply now** when the review confirms it. For a decision already applied, record the outcome as a new decision where applicable, for example `approve` to restore a mistakenly hidden testimony or `lift-restriction`. An erased refused submission cannot be restored; any resubmitted text follows the ordinary consent and moderation rules.
4. Answer the requester with the reasons. A request read after a deferred effect has run is still answered, but the content can no longer be restored.

### A testimony contains a secret

1. Stop serving affected content immediately. Use a known-safe revision where permitted; otherwise hide the testimony for correction. Suppress affected previews and diffs. If a legal hold prevents erasure, keep the affected material inaccessible and complete erasure when allowed.
2. Identify all retained affected revisions and copies, not just the latest. Include revision summaries or other fields that repeat the secret, derived output, and hosted editions. Do not put the value in searches that are logged, records, notices or correspondence.
3. Record the affected revision identifiers and scope in the erase-on-restore journal before erasure. Purge affected bodies and any other fields containing the secret without rewriting the contributor's text. Remove affected derived copies and invalidate caches. Remove affected hosted packages from download immediately and schedule a [privacy revision](publish-privacy-revisions.md), even when the testimony itself is not withdrawn. The replacement uses safe approved content or omits the testimony until such content is available.
4. Invite the contributor to edit from a known-safe revision or submit a fresh copy. Tell them to revoke or rotate an exposed credential without repeating it. Review only safe material; do not reconstruct a purged body to produce a diff.

## Outputs and success criteria

The moderation record identifies the action, its reason, the moderator and time. A purge record additionally identifies the affected revisions and erasure scope, never the secret. No affected revision body or field is available through the service, including to reviewers; no affected hosted artifact remains downloadable. The current journal prevents a restore from reintroducing erased copies. Track any outstanding legal hold or edition replacement until resolved.
