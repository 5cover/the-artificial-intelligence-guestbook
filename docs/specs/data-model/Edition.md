# Edition

Status: Accepted (2026-11-20; amended 2026-12-01)

Public.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `edition_id` | `unique line(30)`, pattern `<cutoff-year>.<revision>` | public | [Identifiers](../identifiers.md#edition-identifiers) |
| `cutoff` | `date` | public | Last `received_at` date included |
| `built_at` | `instant` | public as a date | |
| `supersedes` | `line(30)?` | public | The previous revision, if any |
| `state` | `enum(current, superseded)` | public | |
| `manifest_digest` | `hash` | public | Defined by the archive format (#13) |
| `signature` | `text(10000)?` | public | Defined by the archive format (#13) |

Constraints:

1. the UTC date of `built_at` is later than `cutoff`.
2. `cutoff` is 31 December of the year in `edition_id`.

Rehearsals are not editions: they produce no Edition record and are never published or served ([ADR 0026](../../decisions/0026-cumulative-editions-and-rehearsal-cutoff.md)).

Field presence does not vary by edition state.
