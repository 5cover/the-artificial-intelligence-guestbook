# OperatorCase and ActionEvent

Operational records for the private back office ([ADR 0034](../../decisions/0034-private-back-office-and-action-history.md)). A case groups actions about one operational issue; it is not an immutable global log.

| OperatorCase field | Type | Class | Notes |
| --- | --- | --- | --- |
| `id` | `id` | operational | |
| `kind` | `enum(moderation, report, privacy, edition, service)` | operational | |
| `target_public_id` | `public_id?` | operational | Safe locator where one exists |
| `target_testimony` | `ref(Testimony, nullify)?` | operational | For never-published work; cleared if that testimony is deleted, and removed when the case ends |
| `opened_at` | `instant` | operational | Actual receipt time for a request or report |
| `deadline_at` | `instant?` | operational | Where a response deadline applies |
| `state` | `enum(open, waiting, closed)` | operational | A failed action or pending follow-up cannot be closed |
| `closed_at` | `instant?` | operational | |

| ActionEvent field | Type | Class | Notes |
| --- | --- | --- | --- |
| `case` | `ref(OperatorCase)` | operational | Delete action events as part of case retention before deleting the case; never cascade silently. |
| `actor` | `line(100)?` | operational | Stable operator identifier, not an email address; absent for a named automated job. It is not a contributor-account reference that would be broken by account closure. |
| `job_name` | `line(100)?` | operational | Required when actor is absent |
| `at` | `instant` | operational | UTC |
| `action` | `line(100)` | operational | Named domain or job operation |
| `target_revision` | `ref(Revision, nullify)?` | operational | Exact candidate while its revision row exists; cleared if that row is erased |
| `rule_or_request` | `line(200)?` | operational | Rule code or request reference, not the erased value |
| `outcome` | `enum(succeeded, failed, pending)` | operational | An attempted action is never assumed successful |
| `follow_up` | `line(500)?` | operational | Minimal next step, not testimony text or email body |

An event is written with the domain operation where practical; an interrupted external operation records its observed outcome on retry. Only a successful state change authorizes a public-effect confirmation. Keep history for the linked case's retention period and delete it when that period ends under the [retention schedule](../retention.md); minimal statutory evidence lives in its existing record. Do not copy secret text, erased values or entire messages into either object.
