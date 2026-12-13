# Account

Private.

The private identity behind contributions ([privacy assumptions](../../constitution/privacy-assumptions.md) 2 and 3).

An account is created by its first successful sign-in, never by a sign-in request ([ADR 0036](../../decisions/0036-create-accounts-at-first-sign-in.md)). Until then the address exists only in the [SignInToken](SignInToken.md). The account email cannot be changed in the first release; a contributor who loses access to their mailbox uses the general privacy request path.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `internal_id` | `unique id` | private | Never exposed |
| `email` | `unique email` | private | The only contact and withdrawal channel |
| `created_at` | `instant` | private | The first successful sign-in |
| `last_sign_in_at` | `instant` | private | |
| `interface_locale` | `enum(en, fr)` | private | For emails; more locales later |
| `state` | `enum(active, restricted, closed)` | operational | |
| `restriction_reason` | `line(200)?` | operational | Publishing rule cited (moderation principles, "Practice" 1) |
| `closed_at` | `instant?` | private | Starts the retention clock ([retention schedule](../retention.md#schedule)) |

| Field | Active | Restricted | Closed |
| --- | --- | --- | --- |
| `restriction_reason` | Absent | Required | Absent |
| `closed_at` | Absent | Absent | Required |

Constraints:

1. `last_sign_in_at` and `closed_at`, when present, are not earlier than `created_at`.

No names, photos, phone numbers, postal addresses or identity-provider data are collected.
