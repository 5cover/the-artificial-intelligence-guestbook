# IdentificationRecord

Private, restricted.

The restricted store of identification data retained under LCEN art. 6(V)(A) and Decree 2021-1362 ([ADR 0021](../../decisions/0021-hosting-identification-data-retention.md)). Its first-release contents follow [ADR 0037](../../decisions/0037-first-release-identification-records.md): only data the service already collects.

## Policies

`restricted(identification)` covers identification data kept for the legal purpose and restricted access stated below. It is not public or exported. An account record expires [`five-years`](../data-model.md#named-durations) after closure; a content operation record expires [`one-year`](../data-model.md#named-durations) after the operation ([retention](../retention.md#schedule), rows 5 and 33).

Personal data: The email identifies a contact, and the associated instants and record kind relate to that contact.

Field|Type|Policy|Notes
-|-|-|-
`kind`|`enum(account, create, edit, delete)`|`restricted(identification)`|`account`: the account email retained at closure. `create`, `edit`, `delete`: a content operation by the contributor.
`email`|`email`|`restricted(identification)`|The account email at the time of the event
`account_created_at`|`instant?`|`restricted(identification)`|For `account` only
`at`|`instant`|`restricted(identification)`|The closure instant for `account`; the operation instant otherwise

Constraints:

1. `account_created_at` is present if and only if `kind = 'account'`, and is not later than `at`.

Rules:

1. Write a `create` record with each first submission, an `edit` record with each submitted edit, and a `delete` record with each contributor cancellation, withdrawal or account closure, in the same transaction as the operation. Moderator actions are not contributor operations.
2. Write the `account` record before the account row is deleted at closure.
3. An `account` record expires 5 years after `at` (retention row 5); a content operation record expires 1 year after `at` (row 33). Restoring from a backup never resets these clocks.
4. No reference links a record to an account, testimony or revision, so the store stays separate from active data. Records are never used for sign-in, verification of requests or moderation. They are read only to answer a competent authority with a valid legal basis, through a documented project command.
