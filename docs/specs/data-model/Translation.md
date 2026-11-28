# Translation

Status: Accepted (2026-11-20; amended 2026-11-28)

Public once published.

As required by the [multilingual principles](../../constitution/multilingual-principles.md).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)` | operational | |
| `translation_id` | `line(16)`, lowercase letters and digits | public | Several translations per language are allowed, for example machine and human. |
| `language` | `lang` | public | Differs from the testimony's language |
| `body` | `text(100000)` | public | |
| `source_revision` | `pos` | public | Which revision was translated. A translation of an older revision is flagged as possibly outdated. |
| `producer_kind` | `enum(TranslationProducer)` | public | |
| `producer_name` | `line(200)` | public | For machines: system name and version. For people: as they wish to be credited, or "the project". |
| `created_at` | `instant` | public as a date | |
| `reviewed_at` | `instant?` | public as a date | Present if a person reviewed it. Editions also carry a derived `reviewed` boolean for readability. |
| `state` | `enum(draft, published, retracted)` | operational | |

Constraints:

1. `(testimony, translation_id)` is unique
2. `reviewed_at`, when present, is not earlier than `created_at`.

Field presence does not vary by translation state.

Only published testimonies may be machine-translated, and only through an EU processor under a DPA or a self-hosted system (threat model, section 3.6).
