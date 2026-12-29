# ParentalRequest

Private, short-lived.

A pending request for a parent's or guardian's confirmation of an exact under-16 candidate without standing authorization ([ADR 0042](../../decisions/0042-parallel-parental-confirmation.md)). It is the only application record that keeps the parent's email (retention row 13).

## Policies

`ephemeral(parental)` covers the address, link hash and request data needed for parental confirmation. It is not public or exported. The service uses the request to send and verify the link; the parent can access the exact candidate through the link, not the stored hash. Retention and deletion follow [retention](../retention.md#schedule), row 13.

Personal data: The parent email is contact data; the associated request can relate to the parent and contributor.

Field|Type|Policy|Notes
-|-|-|-
`revision`|`unique ref(Revision)`|`ephemeral(parental)`|The exact candidate the parent is asked to confirm
`parent_email`|`email`|`ephemeral(parental)`|Given by the contributor at submission; must differ from the sign-in address, ignoring case and surrounding whitespace
`token_hash`|`unique hash`|`ephemeral(parental)`|Hash of the single-use link token. The token itself is never stored.
`sent_at`|`instant`|`ephemeral(parental)`|When the latest link was sent
`expires_at`|`instant`|`ephemeral(parental)`|[`parental-confirmation-validity`](../data-model.md#named-durations) after `sent_at`

Constraints:

1. `expires_at > sent_at`.
2. The domain refuses to issue a request or accept a confirmation using the contributor's sign-in address. Tell the contributor to provide another address their parent or guardian controls.

Rules:

1. Create the request when accepting a first submission or edit that needs direct confirmation under [ConsentRecord](ConsentRecord.md), in parallel with moderation.
2. A resend from the contributor's account page replaces `token_hash`, `sent_at` and `expires_at`, within 3 requests per parent address per day.
3. A newer candidate invalidates the earlier link. If the new candidate needs a request, replace the earlier request using its address while it still exists. Otherwise ask for an address again; do not retain the old one to compare them. Apply the sign-in-address constraint and rate limit when issuing either request.
4. Confirmation records `parental_consent_at`, `parental_method` and the parent's withdrawal token hash on the exact candidate's [ConsentRecord](ConsentRecord.md), then deletes the request. If the candidate is already approved, the same operation installs it under the publication rules. A stale, expired or returned candidate cannot be confirmed.
5. At `expires_at`, the link stops authorizing confirmation. The daily job rechecks that the request is still current and due before deleting it. If the candidate is pending or approved, tell the contributor. Delete a never-published submission under the existing expiry rules; for a previously published testimony, leave the edit private and available to submit again, without clearing any hide or changing the approved baseline. If the candidate was returned, delete only the request.
