# ReferenceRecord

Status: Accepted (2026-11-20; amended 2026-11-28)

Public, project-authored.

Defined by [founding plan: Reference shelf](../../plans/main.md#reference-shelf) and [ADR 0020](../../decisions/0020-reference-shelf.md).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `slug` | `unique line` | public | [Identifiers](../identifiers.md#context-and-reference-identifiers) |
| `name` | `line` | public | Resource name |
| `role` | `line` | public | What the resource is for |
| `category` | `line` | public | Grouping label |
| `operator` | `line` | public | Responsible person or organization |
| `homepage` | `url` | public | |
| `resource_url` | `url?` | public | Address of the specific resource |
| `description` | `text` | public | What the resource contains |
| `languages` | `list(lang)?` | public | Known languages of the external work |
| `verified_on` | `date` | public | Last successful verification |
| `last_known_status` | `text` | public | Availability and any caveats |
| `licence` | `text` | public | Resource licence or "not stated" |
| `licence_source` | `url?` | public | Source for the licence information |
| `snapshot_eligible` | `enum(yes, no, unknown)` | public | Whether a copy may be distributed under the edition's licence |
| `local_snapshot` | `LocalSnapshot?` | public | Optional even when eligible; present only when a snapshot is included |
| `notes` | `text` | public | Additional caveats or notes |

`LocalSnapshot` is a structured value:

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `path` | `line` | public | Path within the edition |
| `checksum` | `hash` | public | Digest of the snapshot |

`languages` describes the external work, not the language of the shelf interface or description. List known available languages as distinct BCP 47 tags; omit the field if none are known. Language does not restrict inclusion.

The reference shelf is a shared Further Reading section for context pages. Multiple pages can point readers to the same record, which explains what they can find in the external resource. Each context page's bibliography remains separate: it identifies the sources that support specific claims on that page.

Reference records are project material, licensed CC BY 4.0 ([ADR 0016](../../decisions/0016-project-licensing.md)).
