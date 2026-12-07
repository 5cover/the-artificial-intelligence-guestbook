# Revision

Status: Accepted (2026-11-20; amended 2026-11-28)

A testimony can be edited freely, anywhere in the text: a typo, a sentence in the middle, or a new chapter (owner decision, 2026-11-19). Edits are not limited to addenda. Every edit is just an edit: there is no separate "request changes" step. The revision, which holds the content, is the unit of review (owner decision, 2026-11-19). The public history stays visible as a timeline of dated revisions, but superseded text is not kept once it has been reviewed, so that a contributor can genuinely remove something, such as personal data added by mistake.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)` | operational | |
| `sequence` | `pos` | operational | Order of saving, per testimony |
| `revision_number` | `pos?` | public | Assigned when the revision first becomes public, in order; never reused, because citations name it (identifiers, section 6) |
| `state` | `enum(pending, approved, returned)` | operational | Review state, independent of the testimony state |
| `body` | `markdown(50000)?` | public while shown, private otherwise | Kept only while needed (rule 7) |
| `identity` | `PublicIdentity?` | public while shown, private otherwise | [Public identity](PublicIdentity.md); kept with the body |
| `authorship` | `AuthorshipDisclosure?` | public while shown, private otherwise | [AI-use disclosure](AuthorshipDisclosure.md) |
| `summary` | `line(200)?` | public | Optional "what changed" line written by the contributor |
| `submitted_at` | `instant` | private | |
| `live_at` | `instant?` | public as a date | When the revision became public, if it did |
| `reviewed_at` | `instant?` | operational | |
| `review_record` | `ref(ModerationRecord)?` | operational | For a returned revision: the record with rule, reason and guidance |
| `relationship_to_ai` | `set(enum(RelationshipToAI))?` | public | Must not invite sensitive disclosure (legal research, section 3) |
| `ai_use_frequency` | `enum(AIUseFrequency)?` | public | Optional self-description, not measured usage. Ask "What best describes your use of AI?" Use the enum labels without numeric thresholds. Leaving it blank is distinct from answering `unsure`. |
| `attitude` | `enum(Attitude)?`, self-described | public | Structured field. |
| `tools_used` | `list(line(100))?` | public | Structured field. |
| `prediction` | `text(2000)?`, free text "to leave on record" | public | Structured field. |
| `prediction_horizon` | `year?` | public | Structured field. |

| Field | Pending | Approved | Returned |
| --- | --- | --- | --- |
| `reviewed_at` | Absent | Required | Required |
| `review_record` | Optional | Optional | Required |

Constraints:

1. `(testimony, sequence)` and `(testimony, revision_number)` are unique.
2. `(revision_number IS NULL) = (live_at IS NULL)`.
3. Domain layer: the testimony's `public_revision` and `archived_revision` have a body, and `archived_revision` is `approved`.
4. A revision keeps its identity when it keeps its body. When the body is deleted under rule 7, clear the identity as well.

Rules:

1. **What is reviewed.** A testimony's pending revisions, those saved since its last reviewed revision, are reviewed together, and the moderator decides on the latest. "Submit, then fix a typo a minute later" is one review. The review interface shows the pending revisions as a timeline with exact times, with the whole diff from the last approved revision to the latest and the diff between any two consecutive revisions. Diffs highlight individual changed words, not only lines, in the manner of an editor's side-by-side diff view (exact design in the frontend phase); Python's standard `difflib` computes them.
2. **Approving** marks the pending revisions `approved`. The latest becomes both `public_revision` and `archived_revision`. On first approval the testimony becomes `published` and gets its `public_id`; each revision that becomes public gets the next `revision_number`.
3. **Edits to a published testimony go live at once,** as pending revisions shown publicly, and are reviewed afterwards (owner decision, 2026-11-19). Reports are the safety net, and under the DSA a host acts once it knows (illegal-content protocol, section 2). Exception: edits to the testimony of a contributor under 16 stay private until approved, because the publication restrictions need a moderator. There is no edit size limit.
4. **`public_revision`** is the latest live revision that has not been returned. **`archived_revision`** is the latest approved revision. They differ only while live edits await review.
5. **Returning** marks the pending revisions `returned`, with the rule, the reason and guidance on what to change, sent to the contributor in one email. The latest returned text stays available to the contributor, who edits it; the edit is a new pending revision. Returned revisions are never public. Returning is an ordinary outcome, and its wording must not suggest a sanction: most returns are about accidents made in good faith, such as a colleague's name or a phone number.
6. **Returning on a published testimony** leaves the moderator two options:
   1. keep the previous version: `public_revision` goes back to `archived_revision`, and the testimony stays published. The returned revisions leave the public timeline, and their numbers are not reused;
   2. hide for correction: when the previously approved text itself must not stay public, for example because it contains personal data reported after approval, move the testimony to `awaiting-edit`. It stays hidden until the contributor's edit is approved or the testimony is withdrawn. If no edit comes, it stays hidden indefinitely (owner decision, 2026-11-19).
7. **Bodies kept.** A revision keeps its body while it is the `public_revision`, the `archived_revision`, pending, or the latest returned revision of its testimony. Its body is deleted as soon as it is none of these, so reviewed and superseded text does not accumulate. A secret purge overrides ordinary body retention and also clears any affected fields. Purged bodies and fields are never loaded into review or diffs. Where a legal hold prohibits erasure, block access and complete the purge when permitted. See [moderate testimonies](../../procedures/moderate-testimonies.md#a-testimony-contains-a-secret).
8. **Editions export `archived_revision` only for testimonies eligible for public access** (section 3), never unreviewed text. An edition keeps the revision it captured; a contributor who wants text removed from hosted editions asks for it, and a privacy revision follows (deletion lifecycle, section 1).
9. **There is no moderator redaction.** The moderator never changes a contributor's text, so the public record never carries a "redacted" mark.
10. **The public page** shows a short timeline, folded by default: one line per day, with the date and the summaries of that day's public revisions, ordered by `live_at`.
11. Identity and structured fields are edited with the same flow and appear in the timeline as "details updated", without their old values.
