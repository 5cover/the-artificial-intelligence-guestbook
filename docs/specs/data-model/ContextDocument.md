# ContextDocument

Public, project-authored.

Defined by [founding plan: Contextual material](../../plans/main.md#contextual-material) and [ADR 0019](../../decisions/0019-context-pages.md). Each language version is a separate document linked by `slug`.

## Field policy

`publishable(context)`: Public project-authored context and its revision history. Access and publication follow the context-document and archive rules; edition copies preserve the selected versions. No separate field-specific retention is stated here.

Personal data: Context text and citations can include information about identifiable people; the status of an individual value depends on its content and context.

Field|Type|Policy|Notes
-|-|-|-
`slug`|`line(100)`|`publishable(context)`|[Identifiers](../identifiers.md#context-and-reference-identifiers)
`language`|`lang`|`publishable(context)`|Language of this version
`title`|`line(200)`|`publishable(context)`
`period`|`line(100)`|`publishable(context)`|The period the page describes, in the author's words, for example "2022 to 2027"
`body`|`markdown`|`publishable(context)`|Source in the repository
`published_on`|`date`|`publishable(context)`|First publication
`updated_on`|`date?`|`publishable(context)`|Last revision
`reviewed_on`|`date?`|`publishable(context)`|Last review, even if no changes were needed
`history`|`list(ContextRevision)?`|`publishable(context)`|Short revision history, oldest first; absent until the first revision
`sources`|`list(text(1000))`|`publishable(context)`|Full bibliography entries in citation-number order
`authorship`|`AuthorshipDisclosure?`|`publishable(context)`|The owner's [AI-use disclosure](AuthorshipDisclosure.md), shown with the page and preserved in the edition when present

`ContextRevision` is a structured value:

Field|Type|Policy|Notes
-|-|-|-
`on`|`date`|`publishable(context)`|Date of the revision
`summary`|`line(200)`|`publishable(context)`|What changed

Constraints:

1. `(slug, language)` is unique.
2. When `history` is present, its last `on` equals `updated_on`.

Context documents are project material, licensed CC BY 4.0 ([ADR 0016](../../decisions/0016-project-licensing.md)).
