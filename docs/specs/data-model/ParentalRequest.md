# ParentalRequest

Private, short-lived.

A pending request for a parent's or guardian's confirmation of a first submission declared under 16 ([ADR 0042](../../decisions/0042-parallel-parental-confirmation.md)). It is the only place the parent's email is kept (retention row 13).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `revision` | `unique ref(Revision)` | operational | The exact candidate the parent is asked to confirm |
| `parent_email` | `email` | private | Given by the contributor at submission; must differ from the sign-in address, ignoring case and surrounding whitespace |
| `token_hash` | `unique hash` | operational | Hash of the single-use link token. The token itself is never stored. |
| `sent_at` | `instant` | operational | When the latest link was sent |
| `expires_at` | `instant` | operational | 30 days after `sent_at` |

Constraints:

1. `expires_at > sent_at`.
2. The domain refuses to issue a request or accept a confirmation using the contributor's sign-in address. Tell the contributor to provide another address their parent or guardian controls.

Rules:

1. Create the request with the first submission declared under 16, in parallel with moderation. Only a testimony never published needs one.
2. A resend from the contributor's account page replaces `token_hash`, `sent_at` and `expires_at`, within 3 requests per parent address per day.
3. A newer candidate replaces the request with one for that candidate, sent to the same address.
4. Confirmation records `parental_consent_at`, `parental_method` and the parent's withdrawal token hash on the candidate's [ConsentRecord](ConsentRecord.md), then deletes the request. If the candidate is already approved, the same operation publishes it.
5. At `expires_at`, if the candidate is pending or approved, the daily job deletes the submission and the request and tells the contributor. If the candidate was returned, only the request is deleted; a later edit sends a new one.
