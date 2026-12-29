# Edition

Public.

## Field policy

`publishable(edition)`: Public edition and registry metadata. Published revision metadata remains available for current, disabled and superseded revisions; downloads are blocked for disabled and superseded packages. Package retention and removal follow the archive and deletion lifecycle.

`publishable(edition-date)`: the same policy, but only the UTC calendar date of the stored instant is public or exported ([time rules](../data-model.md#time)).

Personal data: Edition metadata does not by itself establish whether a value is personal data; assess content and linkability in context.

Field|Type|Policy|Notes
-|-|-|-
`edition_id`|`unique line(30)`, pattern `<cutoff-year>.<revision>`|`publishable(edition)`|[Identifiers](../identifiers.md#edition-identifiers)
`cutoff`|`derived date`|`publishable(edition)`|31 December of the year in `edition_id`; last `received_at` date included
`built_at`|`instant`|`publishable(edition-date)`
`snapshot_at`|`instant`|`publishable(edition-date)`|Frozen selection instant, distinct from the receipt cutoff ([ADR 0033](../../decisions/0033-freeze-editions-and-separate-privacy-corrections.md))
`supersedes`|`line(30)?`|`publishable(edition)`|The previous revision, if any
`state`|`enum(current, disabled, superseded)`|`publishable(edition)`|`disabled` blocks download before a privacy replacement is ready
`manifest_digest`|`hash`|`publishable(edition)`|Digest of the signed bag's tag manifest; the completed `tar.gz` digest is also in the external registry ([archive format](../archive-format.md#integrity-and-signature))
`signature`|`text(10000)?`|`publishable(edition)`|Defined by the archive format (#13)

Constraints:

1. the UTC date of `built_at` is later than `cutoff`.

Rehearsals are not editions: they produce no Edition record and are never published or served ([ADR 0026](../../decisions/0026-cumulative-editions-and-rehearsal-cutoff.md)).

Field presence does not vary by edition state.

A newly published revision becomes `current`. A privacy or safety decision changes the affected revision to `disabled` before its download can continue. Publishing a safe replacement changes the predecessor to `superseded` and the replacement to `current`. Neither `disabled` nor `superseded` permits a package download, though its registry metadata remains public. A disabled revision may be restored to `current` only after a recorded finding that the restriction was mistaken and no other restriction remains.
