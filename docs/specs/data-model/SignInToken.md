# SignInToken

Operational, short-lived.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `token_hash` | `unique hash` | operational | Hash of a single-use random token. The token itself is never stored. |
| `email` | `email` | operational | The address it was sent to. Before a first successful sign-in, this is the only place the address exists; no account is created for a request ([Account](Account.md)). |
| `created_at` | `instant` | operational | |
| `expires_at` | `instant` | operational | 15 minutes after creation ([threat model](../threat-model.md#authentication-and-accounts)) |
| `used_at` | `instant?` | operational | |

Constraints:

1. `expires_at > created_at`
2. `used_at`, when present, lies between `created_at` and `expires_at`.

Deleted once used or expired, after at most 24 hours.
