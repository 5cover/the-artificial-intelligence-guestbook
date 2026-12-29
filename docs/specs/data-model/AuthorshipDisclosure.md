# AuthorshipDisclosure

An optional structured value. The constitutional principles are in [authorship disclosure](../../constitution/authorship-disclosure.md).

## AI-use categories

The contributor may select any combination of the following categories. Codes are stable archival values; labels are localized separately.

Code|English label|Meaning
-|-|-
`research-ideation`|Research and ideation|Help finding concepts, brainstorming, or explaining complex subjects
`structuring`|Structuring|Help developing an outline or logically structuring arguments
`drafting`|Drafting|Generation of paragraphs, introductions, conclusions, or summaries
`translation`|Translation|Translation of foreign-language sources or the contributor's own text
`editing-proofreading`|Editing and proofreading|Improving style or syntax, rephrasing, spelling, or grammar correction
`other`|Other|AI use not covered by the categories above

Categories may be combined. Do not preselect any category. There is no explicit `none` or `undisclosed` category.

## Disclosure fields

The disclosure is optional. When present, it contains one or more selected categories, a required `partial` boolean, and any optional details:

Personal data: A disclosure can contain personal data in free text or through its containing record; this depends on its content and context.

Field|Type|Policy|Notes
-|-|-|-
`uses`|`set(enum(AIUse))`|`publishable`|Non-empty set of selected uses
`partial`|`bool`|`publishable`|Whether the selected uses apply only to specific parts of the content
`uses_note`|`line(200)?`|`publishable`|Precision about the usage, or what the `other` use was
`provider`|`line(100)?`|`publishable`|Provider, for example OpenAI or Anthropic
`product`|`line(100)?`|`publishable`|Product, for example ChatGPT or Claude Code
`model`|`line(100)?`|`publishable`|Model name
`model_version`|`line(100)?`|`publishable`|Version, or a representative date when no version exists
`mode_or_setting`|`line(200)?`|`publishable`|Mode or setting, when relevant
`inputs`|`markdown(1000)?`|`publishable`|Information the AI system received or could access
`workflow`|`markdown(1000)?`|`publishable`|Prompts or workflow description
`changes_after`|`markdown(1000)?`|`publishable`|What the contributor changed afterward
`comment`|`markdown(1000)?`|`publishable`|Other relevant comment

Field policy: `publishable` fields are eligible for public representation through their containing object, not simply because a value is stored. For a testimony, the selected revision, access and retention rules in [Revision](Revision.md#body-retention-and-access) apply. A [context document](ContextDocument.md) instead carries the owner's disclosure, shown with the page and preserved in editions when present. Container-specific rules govern access and retention.

Rules:

1. When no AI-use category is selected, `Revision.authorship` is null. The `partial` flag and all detail fields are absent. When the application presents AI involvement for that revision, it displays "Undisclosed" ("Non déclarée" in French), not "No AI used". Public JSON and edition JSON omit `authorship`; omission means no disclosure was given, not that no AI was used.
2. When one or more categories are selected, `partial` is required. `false` means the declared uses apply across the whole work; `true` means they apply only to specific parts. The contributor identifies those parts in the content itself when useful. The system does not store or infer spans.
3. Detail fields are available only when at least one category is selected. Every detail is optional; contributors are not required to identify a provider, model, prompt or workflow.
4. A published disclosure is the contributor's statement. The project does not verify, override or infer AI use and does not run AI-detection tools.
5. The contributor's use of translation is an AI-use disclosure when applicable. Project-hosted testimony translations and their separate provenance are deferred ([ADR 0032](../../decisions/0032-simplify-first-release-and-defer-translations.md)).
