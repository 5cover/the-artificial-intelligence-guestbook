# ModerationRecord

Status: Accepted (2026-11-20; amended 2026-11-28)

Operational.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)?` | operational | Cleared at withdrawal unless a legal hold applies (deletion lifecycle, section 3) |
| `revision` | `ref(Revision)?` | operational | The latest revision of the review decided (section 2.5, rule 1) |
| `decision` | `enum(approve, return, return-and-hide, remove, quarantine, lift-hold, restrict-account)` | operational | `return` keeps a safe previous version public; `return-and-hide` moves the testimony to `awaiting-edit`; `quarantine` starts a legal hold; `lift-hold` ends it ([Testimony](Testimony.md), section 2.3.3, rule 3) |
| `reason` | `text(1000)?` | operational | Contributor-facing explanation included in the statement of reasons. Cite the applicable publishing rule identifiers. Give actionable guidance on returns; for serious violations, use only the detail needed to explain the decision. |
| `note` | `text(5000)?` | operational | Private moderator note. Must not copy the offending content (#41). |
| `decided_by` | `line(100)` | operational | |
| `decided_at` | `instant` | operational | |
| `statement_sent_at` | `instant?` | operational | Statement of reasons to the contributor (DSA art. 17, legal research section 5) |
