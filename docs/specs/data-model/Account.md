# Account

Status: Accepted (2026-11-20; amended 2026-11-28)

Private.

The private identity behind contributions ([privacy assumptions](../../constitution/privacy-assumptions.md) 2 and 3).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `internal_id` | `unique id` | private | Never exposed |
| `email` | `unique email` | private | The only contact and withdrawal channel |
| `email_verified_at` | `instant?` | private | Set by the first successful magic-link sign-in |
| `created_at` | `instant` | private | |
| `last_sign_in_at` | `instant?` | private | |
| `interface_locale` | `enum(en, fr)` | private | For emails; more locales later |
| `state` | `enum(active, restricted, closed)` | operational | |
| `restriction_reason` | `line(200)?` | operational | Publishing rule cited (moderation principles, "Practice" 1) |
| `closed_at` | `instant?` | private | Starts the retention clock (section 6) |

| Field | Active | Restricted | Closed |
| --- | --- | --- | --- |
| `restriction_reason` | Absent | Required | Absent |
| `closed_at` | Absent | Absent | Required |

Constraints:

1. `email_verified_at`, `last_sign_in_at` and `closed_at`, when present, are not earlier than `created_at`.

No names, photos, phone numbers, postal addresses or identity-provider data are collected.
