# Revision

A testimony can be edited freely, anywhere in the text: a typo, a sentence in the middle, or a new chapter. Edits are not limited to addenda. Every edit is just an edit: there is no separate "request changes" step. The revision, which holds the content, is the unit of review. The public history stays visible as a timeline of dated revisions, but superseded text is not kept once it has been reviewed, so that a contributor can genuinely remove something, such as personal data added by mistake.

Personal data: Bodies, metadata and references can relate to the contributor or others; publication or pseudonymity does not settle identifiability.

Field|Type|Policy|Notes
-|-|-|-
`testimony`|`ref(Testimony)`|`managed`|Removed in the order given by the [erase order](../deletion-lifecycle.md#erase-order).
`sequence`|`pos`|`managed`|Order of saving, per testimony
`revision_number`|`pos?`|`publishable`|Assigned when the revision first becomes public, in order; never reused, because citations name it ([identifiers](../identifiers.md#citation))
`state`|`enum(pending, approved, returned)`|`managed`|Review state, independent of the testimony state
`body`|`markdown(50000)?`|`publishable`|Null unless retained under [body retention](#body-retention-and-access)
`language`|`lang?`|`publishable`|Declared main language of this body ([Text format](Testimony.md#text-format)); the selected approved revision supplies the testimony's original language
`identity`|`PublicIdentity?`|`publishable`|[Public identity](PublicIdentity.md); kept with the body
`authorship`|`AuthorshipDisclosure?`|`publishable`|Null when no [AI-use disclosure](AuthorshipDisclosure.md) was given.
`summary`|`line(200)?`|`publishable`|Optional "what changed" line written by the contributor
`submitted_at`|`instant`|`managed`
`live_at`|`instant?`|`publishable(date)`|When the revision became public, if it did
`reviewed_at`|`instant?`|`managed`
`review_record`|`ref(ModerationRecord)?`|`managed`|For an active returned candidate: the record with rule, reason and guidance. Clear before deleting an inactive record at its retention limit.
`relationship_to_ai`|`set(enum(RelationshipToAI))?`|`publishable`|Must not invite sensitive disclosure ([legal research on special-category data](../../research/legal-landscape.md#special-category-data-art-9))
`ai_use_frequency`|`enum(AIUseFrequency)?`|`publishable`|Optional self-description, not measured usage. Ask "What best describes your use of AI?" Use the enum labels without numeric thresholds. Leaving it blank is distinct from answering `unsure`.
`attitude`|`enum(Attitude)?`, self-described|`publishable`|Structured field.
`tools_used`|`list(line(100))?`|`publishable`|Structured field.
`prediction`|`text(2000)?`, free text "to leave on record"|`publishable`|Structured field.
`prediction_horizon`|`year?`|`publishable`|Structured field.

Field policy: `publishable` describes potential public representation, subject to the selected revision, the public access rule and the [body-retention and access rules](#body-retention-and-access). Public timeline metadata follows those same rules; superseded bodies and private edit counts do not enter it. `publishable(date)` permits only the UTC date of the instant. `managed` fields are nonpublic operational or private data used for revision ordering, review and lifecycle work; their retention and access follow the rules below and the [retention schedule](../retention.md).

Field|Pending|Approved|Returned
-|-|-|-
`reviewed_at`|Absent|Required|Required
`review_record`|Optional|Optional|Required while this is the active returned candidate; otherwise optional

Constraints:

1. `(testimony, sequence)` and `(testimony, revision_number)` are unique.
2. `(revision_number IS NULL) = (live_at IS NULL)`.
3. Domain layer: the testimony's `public_revision` and `archived_revision` have a body, and `archived_revision` is `approved`.
4. A revision keeps its identity when it keeps its body. When the body is deleted under rule 7, clear the identity as well.
5. `prediction_horizon IS NOT NULL` implies `prediction IS NOT NULL`.
6. A retained revision body has a declared language. Clearing the body clears its language.
7. An active returned candidate retains its review record until the candidate is superseded, withdrawn or deleted; the record may then expire under the retention schedule.

Rules:

1. **What is reviewed.** Review the latest submitted edit against the retained safe approved revision, if any. Saving a newer submitted edit supersedes the earlier candidate; a reviewer cannot approve a stale candidate. Do not retain intermediate bodies just to show a sequence of diffs.
2. **Approving** records moderator approval of the current candidate. Install it as the approved baseline only once its required consent is also present. If direct parental confirmation is still missing, store the approval without installing the baseline; confirmation of that exact candidate can complete installation ([ParentalRequest](ParentalRequest.md)). Assign `public_id` and `published_at` only on first publication. Apply [contributor hiding](Testimony.md#contributor-hiding) when installing the new baseline, not when merely recording approval that cannot yet take effect. Assign a public revision number and `live_at` on first public exposure of that revision, not while it remains hidden.
3. **Edits are private until approved**, for all contributors. The last safe approved version stays live only while it meets the public access rule.
4. **Revision selection.** In `published`, the derived public revision is the current approved archived revision, even if an independent hide blocks access. In `awaiting-edit`, the public revision is absent. A retained approved baseline may remain for correction or for the custodian to establish whether it can be restored.
5. **Returning** marks the candidate `returned` and provides guidance. Keep the latest safe returned text only while it is the active correction candidate. Returning does not clear contributor hiding.
6. **Returning on a published testimony** keeps the safe approved version or moves the testimony to `awaiting-edit` when it cannot remain public.
7. **Body retention** is defined below.
8. **Editions export the latest approved public revision at the snapshot instant only for eligible testimonies** ([public access rule](Testimony.md#state-transitions)), never unreviewed text. An edition keeps the revision it captured; a contributor who wants text removed from hosted editions asks for a privacy correction ([deletion lifecycle](../deletion-lifecycle.md#requests)).
9. **There is no moderator redaction.** The moderator never changes a contributor's text, so the public record never carries a "redacted" mark.
10. **The public page** shows a short timeline, folded by default: one line per day, with the date and the summaries of that day's public revisions, ordered by `live_at`.
11. Identity and structured fields are edited with the same flow and appear in the timeline as "details updated", without their old values.
12. A contributor may correct the language when editing. The candidate revision retains it for review; approval makes that revision's language public with its body, while a return leaves the current public language unchanged. Erasing a revision body also clears its language.

## Body retention and access

A body is null by default after it ceases to have an active use. Keep it only if it is the current approved baseline for display, export or correction, or the current candidate awaiting moderation, parental confirmation, or resubmission after it was returned or its parental request expired. A legal hold preserves material in scope without making it available in ordinary views. A [secret purge](../../procedures/moderate-testimonies.md#a-testimony-contains-a-secret) overrides ordinary retention; if preservation is required, block access and complete erasure when allowed. Clear identity and other superseded revision payload when no longer needed, except for the public timeline metadata below.

Audience|What is available
-|-
Public|Current approved content only when eligible; prior publicly exposed revision numbers, dates and safe summaries. No old bodies, prior field values or private edit count. Published editions retain their captured approved versions unless revised for privacy.
Contributor|Current approved version and their active edit or returned candidate, with its status and guidance, subject to access restrictions. No private revision-history browser.
Moderator|Retained safe baseline and current candidate, with their diff where both exist, and private revision metadata for review. No erased bodies or ordinary access to held content.

The operational revision rows retain sequence, state, timestamps and review references as applicable, even when their bodies are null, until deletion under the lifecycle. Ten saved edits can leave ten revision rows without retaining ten bodies or exposing ten events to readers.
