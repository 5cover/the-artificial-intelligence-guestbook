# WithdrawalRequest

Status: Accepted (2026-11-20; amended 2026-11-28)

Operational, then minimal evidence.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `scope` | `enum(testimony, field, earlier-text, account)` | operational | The testimony; one public-identity field; superseded text still present in hosted editions (section 2.5, rule 8); or the testimony and the account |
| `field_name` | `enum(display_name, age_range, country, region, languages, profession, activity_domain, activity_domain_note, organization, organization_type, organization_type_note, relationship_to_ai, relationship_to_ai_note, link)?` | operational | For `scope = 'field'` only |
| `testimony` | `ref(Testimony)?` | operational | Cleared when the request completes |
| `requested_at` | `instant` | operational | |
| `verified_at` | `instant?` | operational | Verification by magic link to the account email |
| `steps` | `list(enum(...))` | operational | Propagation checklist ([deletion lifecycle](../deletion-lifecycle.md), section 3) |
| `public_id` | `public_id?` | evidence | Kept after completion, with no account link (legal research, section 10) |
| `completed_at` | `instant?` | evidence | |
| `minor_at_collection` | `bool` | evidence | Whether the accelerated erasure right for data collected from minors applied (Loi I&L art. 51 II) |

Constraints:

1. `(scope = 'field') = (field_name IS NOT NULL)`.
2. `requested_at <= verified_at <= completed_at`, where present.
3. `completed_at IS NOT NULL` implies `testimony IS NULL`.
