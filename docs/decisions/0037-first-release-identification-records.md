# 0037. Retain only already collected identification data in the first release

Status: Accepted (2026-12-13)

## Context

[ADR 0021](0021-hosting-identification-data-retention.md) applies the hosting retention regime of Decree 2021-1362 and required mapping the fields actually collected before launch. Until that mapping existed, an implementation could not tell what a submission, edit or deletion must write to the restricted store, and the data model had no object for it. ADR 0021 forbids introducing raw IP logging for the decree alone, and says rotating anti-abuse hashes cannot be assumed to satisfy Article 5.

The alternative was to collect originating IP addresses for content operations into the restricted store only. That would satisfy a broader reading of Article 5, but it contradicts the rule that no raw IP address enters a persistent store and would create a high-risk dataset.

## Decision

1. Under Article 8, the first release retains only covered data it already collects. It collects no Article 5 connection identifiers and no Article 3 data beyond the account email.
2. The restricted store holds the account email with the account's creation and closure instants, kept 5 years from closure, and, for each content operation by the contributor (creation, edit or deletion), the account email and the operation's instant, kept 1 year from the operation. The [IdentificationRecord](../specs/data-model/IdentificationRecord.md) object defines it.
3. Closing an account writes its record to the restricted store and then deletes the account row. There is no retained closed account.

## Consequences

- The restricted store is implementable and testable now, and the retention rows 5, 32 and 33 name concrete data.
- The [legal review](0007-privacy-review-path.md) confirms this mapping, in particular that not collecting originating connection data is permissible under Article 8. If it is not, the field list of IdentificationRecord changes without a model redesign.
- This records the mapping that ADR 0021's consequences required before launch.
