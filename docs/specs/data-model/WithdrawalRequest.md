# WithdrawalRequest

Operational, then minimal evidence.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `scope` | `enum(testimony, account, other)` | operational | Full testimony withdrawal, account closure, or a narrower or third-party privacy request handled through the back office |
| `request_summary` | `text(1000)?` | operational | Minimal scope for `other`, without copying the email or erased values |
| `testimony` | `ref(Testimony)?` | operational | Cleared when the request completes, before a never-published testimony can be deleted |
| `requested_at` | `instant` | operational | |
| `verified_at` | `instant?` | operational | Contributor verification by a fresh magic link or a sign-in within the last 15 minutes ([deletion lifecycle](../deletion-lifecycle.md#requests)), possession of the parent's withdrawal link, or proportionate verification for another data subject |
| `steps` | `list(enum(...))` | operational | Propagation checklist ([deletion lifecycle](../deletion-lifecycle.md#testimony-withdrawal-procedure)) |
| `public_id` | `public_id?` | evidence | Kept after completion, with no account link ([legal research on withdrawal and archival editions](../../research/legal-landscape.md#right-to-erasure-withdrawal-and-archival-editions)) |
| `completed_at` | `instant?` | evidence | |
| `minor_at_collection` | `enum(yes, no, unknown)` | evidence | The 16-or-over gate does not establish adulthood; do not delay erasure while resolving an unknown age |

Constraints:

1. `scope = 'other'` requires a request summary while the case is active.
2. `requested_at <= verified_at <= completed_at`, where present.
3. `completed_at IS NOT NULL` implies `testimony IS NULL`.
