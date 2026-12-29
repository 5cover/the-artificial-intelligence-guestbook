# WithdrawalRequest

Operational, then minimal evidence.

## Policies

`managed(withdrawal)` covers the information needed to process and propagate a withdrawal. It is not public or exported and is kept until completion ([retention](../retention.md#schedule), row 17).

`evidence(withdrawal)` covers minimal evidence of completion. It is not public or exported; authorized compliance operations use it. The public ID and completion date are kept for [`five-years`](../data-model.md#named-durations) after completion ([retention](../retention.md#schedule), row 18).

Personal data: A request can relate to a requester or contributor through its scope, reference or identifier; assess remaining evidence in its context.

Field|Type|Policy|Notes
-|-|-|-
`scope`|`enum(testimony, account, other)`|`managed(withdrawal)`|Full testimony withdrawal, account closure, or a narrower or third-party privacy request handled through the back office
`request_summary`|`text(1000)?`|`managed(withdrawal)`|Minimal scope for `other`, without copying the email or erased values
`testimony`|`ref(Testimony)?`|`managed(withdrawal)`|Cleared when the request completes, before a never-published testimony can be deleted
`requested_at`|`instant`|`managed(withdrawal)`
`verified_at`|`instant?`|`managed(withdrawal)`|Contributor verification by a fresh magic link or a sign-in within the last 15 minutes ([deletion lifecycle](../deletion-lifecycle.md#requests)), possession of the parent's withdrawal link, or proportionate verification for another data subject
`steps`|`list(enum(...))`|`managed(withdrawal)`|Propagation checklist ([deletion lifecycle](../deletion-lifecycle.md#testimony-withdrawal-procedure))
`public_id`|`public_id?`|`evidence(withdrawal)`|Kept after completion, with no account link ([legal research on withdrawal and archival editions](../../research/legal-landscape.md#right-to-erasure-withdrawal-and-archival-editions))
`completed_at`|`instant?`|`evidence(withdrawal)`

Constraints:

1. `scope = 'other'` requires a request summary while the case is active.
2. `requested_at <= verified_at <= completed_at`, where present.
3. `completed_at IS NOT NULL` implies `testimony IS NULL`.
