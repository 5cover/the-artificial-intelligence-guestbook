# ContextDocument

Public, project-authored.

Defined by [founding plan: Contextual material](../../plans/main.md#contextual-material) and [ADR 0019](../../decisions/0019-context-pages.md). Each language version is a separate document linked by `slug`.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `slug` | `line(100)` | public | [Identifiers](../identifiers.md#context-and-reference-identifiers) |
| `language` | `lang` | public | Language of this version |
| `title` | `line(200)` | public | |
| `period` | `line(100)` | public | The period the page describes, in the author's words, for example "2022 to 2027" |
| `body` | `markdown` | public | Source in the repository |
| `published_on` | `date` | public | First publication |
| `updated_on` | `date?` | public | Last revision |
| `reviewed_on` | `date?` | public | Last review, even if no changes were needed |
| `history` | `list(ContextRevision)?` | public | Short revision history, oldest first; absent until the first revision |
| `sources` | `list(text(1000))` | public | Full bibliography entries in citation-number order |
| `authorship` | `AuthorshipDisclosure?` | public | The owner's [AI-use disclosure](AuthorshipDisclosure.md), shown with the page and preserved in the edition when present |

`ContextRevision` is a structured value:

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `on` | `date` | public | Date of the revision |
| `summary` | `line(200)` | public | What changed |

Constraints:

1. `(slug, language)` is unique.
2. When `history` is present, its last `on` equals `updated_on`.

Context documents are project material, licensed CC BY 4.0 ([ADR 0016](../../decisions/0016-project-licensing.md)).
