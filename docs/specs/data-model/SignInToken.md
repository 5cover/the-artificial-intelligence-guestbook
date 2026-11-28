# SignInToken

Status: Accepted (2026-11-20; amended 2026-11-28)

Operational, short-lived.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `token_hash` | `unique hash` | operational | Hash of a single-use random token. The token itself is never stored. |
| `email` | `email` | operational | The address it was sent to |
| `created_at` | `instant` | operational | |
| `expires_at` | `instant` | operational | 15 minutes after creation (threat model, section 3.1) |
| `used_at` | `instant?` | operational | |

Constraints:

1. `expires_at > created_at`
2. `used_at`, when present, lies between `created_at` and `expires_at`.

Deleted once used or expired, after at most 24 hours.
