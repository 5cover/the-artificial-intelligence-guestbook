# 0021. Retain identification data required of hosting services

Status: Accepted (2026-11-29)

Issue: #12, #18, #19

## Context

The owner confirmed that the Guestbook will apply the hosting retention regime under [LCEN Article 6(V)(A)](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000054744218/2026-09-28). The one-year email rule in ADR 0013 D2 misclassified email under Article 3; [Decree 2021-1362](https://www.legifrance.gouv.fr/loda/id/JORFTEXT000044228912) expressly lists it under Article 2.

## Decision

This supersedes D2 only in [ADR 0013](0013-legal-bases-and-minors.md).

- Retain the account email itself for five years from the end of the user contract. Account closure ends that contract. A hash does not replace the retained address.
- Retain other account identifiers covered by Article 3 for one year from contract end or account closure, as applicable. Retain hosting connection data covered by Article 5 for one year from each covered content operation, including creations, edits and deletions under Article 7. Apply any specific lawful preservation requirement separately.
- Under Article 8, retain only covered data actually collected. Do not expand signup data collection or introduce raw IP logging on the strength of this decree alone. Do not assume rotating anti-abuse hashes satisfy Article 5.
- Keep legally retained data separate from active accounts and content, accessible only for the legal obligation and disclosed only to competent authorities on a valid legal basis. Expire it on its original statutory clock. GDPR Articles 6(1)(c) and 17(3)(b) apply to the extent necessary for that obligation.

## Consequences

[ADR 0037](0037-first-release-identification-records.md) records the first-release mapping of the fields collected by the application, proxy and processors to Articles 2 to 8. Confirm uncertain mappings through the [privacy review](0007-privacy-review-path.md). Apply the resulting retention and access rules to closure, scheduled expiry, backups and recovery. This decision does not set retention for illegal-content case files.
