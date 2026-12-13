# ModerationRecord

Operational.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)?` | operational | Cleared at withdrawal unless a legal hold applies ([deletion lifecycle](../deletion-lifecycle.md#testimony-withdrawal-procedure)) |
| `account` | `ref(Account)?` | operational | Required for `restrict-account` and `lift-restriction`, absent otherwise. Cleared at account closure |
| `revision_sequence` | `pos?` | operational | The latest revision of the review decided ([Revision](Revision.md), rule 1); remains traceable after a refused candidate's revision row is erased |
| `purged_revision_sequences` | `set(pos)?` | operational | Required and nonempty for `purge-revisions`, absent otherwise. Identifies revision metadata, never erased values. |
| `decision` | `enum(approve, return, refuse, return-and-hide, remove, quarantine, lift-hold, restrict-account, lift-restriction, purge-revisions)` | operational | `refuse` closes a never-published submission without a public ID; `return` keeps a safe previous version public; `return-and-hide` moves the testimony to `awaiting-edit`; `quarantine` starts a legal hold; `lift-hold` ends it ([Testimony](Testimony.md#active-legal-hold-operational), rule 3); `restrict-account` and `lift-restriction` start and end an account restriction ([ADR 0025](../../decisions/0025-moderator-totp-and-recorded-destructive-actions.md)) |
| `reason` | `text(1000)?` | operational | Contributor-facing explanation included in the statement of reasons. Cite the applicable publishing rule identifiers. Give actionable guidance on returns; for serious violations, use only the detail needed to explain the decision. |
| `note` | `text(5000)?` | operational | Private moderator note. Must not copy the offending content (#41). |
| `decided_by` | `line(100)` | operational | |
| `decided_at` | `instant` | operational | |
| `statement_sent_at` | `instant?` | operational | Statement of reasons to the contributor (DSA art. 17, [legal research on DSA and hosting duties](../../research/legal-landscape.md#dsa-information-society-services-and-lcen-hosting-duties)) |

For the action list and operator steps, see [moderate testimonies](../../procedures/moderate-testimonies.md). A purge record uses its private note for the field scope and tracking, not for the purged value.

Revision sequences are local to the target testimony. A record without a retained testimony reference keeps them only for the life of its case; they are not public identifiers and never point to erased content.

Notify each affected user by email for every moderation decision, including approval, return, purge and account actions, where lawful and a usable contact channel exists. Send after the decision commits, with retry on delivery failure; record when sent or why it was withheld or unavailable. Include the outcome and whether the testimony is now visible when relevant, without disclosing secrets.
