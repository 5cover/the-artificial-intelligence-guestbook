# ParentalRequest

Private, short-lived.

A pending request for a parent's or guardian's confirmation of a first submission declared under 16 ([ADR 0042](../../decisions/0042-parallel-parental-confirmation.md)). It is the only place the parent's email is kept (retention row 13).

## Policies

`ephemeral(parental)` covers the address, link hash and request data needed for parental confirmation. It is not public or exported. The service uses the request to send and verify the link; the parent can access the exact candidate through the link, not the stored hash. The request is deleted on confirmation, replacement or expiry, at most [`thirty-days`](../data-model.md#named-durations) after the latest link was sent ([retention](../retention.md#schedule), row 13).

Personal data: The parent email is contact data; the associated request can relate to the parent and contributor.

Field|Type|Policy|Notes
-|-|-|-
`revision`|`unique ref(Revision)`|`ephemeral(parental)`|The exact candidate the parent is asked to confirm
`parent_email`|`email`|`ephemeral(parental)`|Given by the contributor at submission; must differ from the sign-in address, ignoring case and surrounding whitespace
`token_hash`|`unique hash`|`ephemeral(parental)`|Hash of the single-use link token. The token itself is never stored.
`sent_at`|`instant`|`ephemeral(parental)`|When the latest link was sent
`expires_at`|`instant`|`ephemeral(parental)`|`thirty-days` after `sent_at`

Constraints:

1. `expires_at > sent_at`.
2. The domain refuses to issue a request or accept a confirmation using the contributor's sign-in address. Tell the contributor to provide another address their parent or guardian controls.

Rules:

1. Create the request with the first submission declared under 16, in parallel with moderation. Only a testimony never published needs one.
2. A resend from the contributor's account page replaces `token_hash`, `sent_at` and `expires_at`, within 3 requests per parent address per day.
3. A newer candidate invalidates the earlier candidate's link; a confirmation of the earlier candidate does not authorize the new one. If its request still exists, replace it with a request for the new candidate at the stored address. Otherwise ask the contributor to enter the parent's address again and create a request for the new candidate. Do not retain the earlier address solely to compare it; the new address need not match it. In either case apply the sign-in-address constraint and rate limit.
4. Confirmation records `parental_consent_at`, `parental_method` and the parent's withdrawal token hash on the candidate's [ConsentRecord](ConsentRecord.md), then deletes the request. If the candidate is already approved, the same operation publishes it.
5. At `expires_at`, if the candidate is pending or approved, the daily job deletes the submission and the request and tells the contributor. If the candidate was returned, only the request is deleted; a later edit sends a new one.
