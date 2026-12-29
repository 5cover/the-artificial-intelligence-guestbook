# SignInToken

Operational, short-lived.

## Policies

`ephemeral(sign-in)` covers data for a single-use sign-in link. It is not public or exported. Authentication uses the record; the recipient gets the link, not its stored hash. Validity and deletion follow [retention](../retention.md#schedule), row 1.

Personal data: The email is contact data; the token record and verifier can be linkable to its recipient.

Field|Type|Policy|Notes
-|-|-|-
`token_hash`|`unique hash`|`ephemeral(sign-in)`|Hash of a single-use random token. The token itself is never stored.
`email`|`email`|`ephemeral(sign-in)`|The address it was sent to. Before a first successful sign-in, this is the only place the address exists; no account is created for a request ([Account](Account.md)).
`created_at`|`instant`|`ephemeral(sign-in)`
`expires_at`|`instant`|`ephemeral(sign-in)`|[`sign-in-validity`](../data-model.md#named-durations) after creation
`used_at`|`instant?`|`ephemeral(sign-in)`

Constraints:

1. `expires_at > created_at`
2. `used_at`, when present, lies between `created_at` and `expires_at`.
