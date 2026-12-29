# ReferenceRecord

Public, project-authored.

Defined by [founding plan: Reference shelf](../../plans/main.md#reference-shelf) and [ADR 0020](../../decisions/0020-reference-shelf.md).

## Field policy

`publishable(reference)`: Public project-authored reference material. Access and inclusion follow the reference shelf and archive rules. No separate field-specific retention is stated here.

Personal data: Names, operator details, descriptions or links can refer to identifiable people, depending on their content and context.

Field|Type|Policy|Notes
-|-|-|-
`slug`|`unique line`|`publishable(reference)`|[Identifiers](../identifiers.md#context-and-reference-identifiers)
`name`|`line`|`publishable(reference)`|Resource name
`role`|`line`|`publishable(reference)`|What the resource is for
`category`|`line`|`publishable(reference)`|Grouping label
`operator`|`line`|`publishable(reference)`|Responsible person or organization
`homepage`|`url`|`publishable(reference)`
`resource_url`|`url?`|`publishable(reference)`|Address of the specific resource
`description`|`text`|`publishable(reference)`|What the resource contains
`languages`|`list(lang)?`|`publishable(reference)`|Known languages of the external work
`verified_on`|`date`|`publishable(reference)`|Last successful verification
`last_known_status`|`text`|`publishable(reference)`|Availability and any caveats
`licence`|`text`|`publishable(reference)`|Resource licence or "not stated"
`licence_source`|`url?`|`publishable(reference)`|Source for the licence information
`notes`|`text`|`publishable(reference)`|Additional caveats or notes

`languages` describes the external work, not the language of the shelf interface or description. List known available languages as distinct BCP 47 tags; omit the field if none are known. Language does not restrict inclusion.

The reference shelf is a shared Further Reading section for context pages. Multiple pages can point readers to the same record, which explains what they can find in the external resource. Each context page's bibliography remains separate: it identifies the sources that support specific claims on that page.

Reference records are project material, licensed CC BY 4.0 ([ADR 0016](../../decisions/0016-project-licensing.md)).
