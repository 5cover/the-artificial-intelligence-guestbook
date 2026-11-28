# AuthorshipDisclosure

Status: Accepted (2026-11-28)

An optional structured value used by testimony revisions and context documents. The constitutional principles are in [authorship disclosure](../../constitution/authorship-disclosure.md).

## AI-use categories

The contributor may select any combination of the following categories. Codes are stable archival values; labels are localized separately.

| Code | English label | Meaning |
| --- | --- | --- |
| `research-ideation` | Research and ideation | Help finding concepts, brainstorming, or explaining complex subjects |
| `structuring` | Structuring | Help developing an outline or logically structuring arguments |
| `drafting` | Drafting | Generation of paragraphs, introductions, conclusions, or summaries |
| `translation` | Translation | Translation of foreign-language sources or the contributor's own text |
| `editing-proofreading` | Editing and proofreading | Improving style or syntax, rephrasing, spelling, or grammar correction |
| `other` | Other | AI use not covered by the categories above |

No selected category means that the contributor declares no AI use. There is no explicit `none` or `undisclosed` value. Categories may be combined.

## Disclosure fields

The disclosure is optional. When present, it contains one or more selected categories, a required `partial` boolean, and any optional details:

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `uses` | `set(enum(AIUse))` | public | Non-empty set of selected uses |
| `partial` | `bool` | public | Whether the selected uses apply only to specific parts of the content |
| `other_note` | `line(200)?` | public | What the `other` use was |
| `provider` | `line(100)?` | public | Provider, for example OpenAI or Anthropic |
| `product` | `line(100)?` | public | Product, for example ChatGPT or Claude Code |
| `model` | `line(100)?` | public | Model name |
| `model_version` | `line(100)?` | public | Version, or a representative date when no version exists |
| `mode_or_setting` | `line(200)?` | public | Mode or setting, when relevant |
| `inputs` | `markdown(1000)?` | public | Information the AI system received or could access |
| `workflow` | `markdown(1000)?` | public | Prompts or workflow description |
| `changes_after` | `markdown(1000)?` | public | What the contributor changed afterward |
| `comment` | `markdown(1000)?` | public | Other relevant comment |

Rules:

1. When no AI-use category is selected, the disclosure is absent. The `partial` flag and all detail fields are absent as well.
2. When one or more categories are selected, `partial` is required. `false` means the declared uses apply across the whole work; `true` means they apply only to specific parts. The contributor identifies those parts in the content itself when useful. The system does not store or infer spans.
3. Detail fields are available only when at least one category is selected. Every detail is optional; contributors are not required to identify a provider, model, prompt or workflow.
4. `other_note` is available only when `other` is selected. Selecting `other` does not require a note.
5. A published disclosure is the contributor's statement. The project does not verify, override or infer AI use and does not run AI-detection tools.
6. A translation has its own translation provenance under the [multilingual principles](../../constitution/multilingual-principles.md). Translation provenance does not add an AI-use category to the source testimony automatically.

## Reuse

This concept may be reused for contextual pages or other authored material if those objects define who supplies the disclosure and where it is published. Reuse does not imply that every object needs an AI disclosure.
