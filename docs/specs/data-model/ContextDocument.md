# ContextDocument

Status: Accepted (2026-11-20; amended 2026-11-28)

Public, project-authored.

Defined by [founding plan: Contextual material](../../plans/main.md#contextual-material) and [ADR 0019](../../decisions/0019-context-pages.md). Each language version is a separate document linked by `slug`.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `slug` | `line(100)` | public | [Identifiers](../identifiers.md#context-and-reference-identifiers) |
| `language` | `lang` | public | Language of this version |
| `title` | `line(200)` | public | |
| `body` | `markdown` | public | Source in the repository |
| `published_on` | `date` | public | First publication |
| `updated_on` | `date?` | public | Last revision |
| `reviewed_on` | `date?` | public | Last review, even if no changes were needed |
| `sources` | `list(text(1000))` | public | Full bibliography entries in citation-number order |
| `authorship` | `AuthorshipDisclosure?` | public | The owner's [AI-use disclosure](AuthorshipDisclosure.md), shown with the page and preserved in the edition when present |

Constraints:

1. `(slug, language)` is unique.

Context documents are project material, licensed CC BY 4.0 ([ADR 0016](../../decisions/0016-project-licensing.md)).
