# Edition

Status: Accepted (2026-11-20; amended 2026-11-28)

Public.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `edition_id` | `unique line(30)`, pattern `<cutoff-year>.<revision>` or `<year>-rehearsal.<n>` | public | [Identifiers](../identifiers.md), section 4 |
| `cutoff` | `date` | public | Last `received_at` date included |
| `built_at` | `instant` | public as a date | |
| `supersedes` | `line(30)?` | public | The previous revision, if any |
| `state` | `enum(rehearsal, current, superseded)` | public | |
| `manifest_digest` | `hash` | public | Defined by the archive format (#13) |
| `signature` | `text(10000)?` | public | Defined by the archive format (#13) |

Constraints:

1. the UTC date of `built_at` is later than `cutoff`.

Field presence does not vary by edition state.
