# Identification export and recovery preferences

The owner selected "3. 2." and "4. 1." in the reply beginning "1. couldn't we perform the ordinary parenth auth flow?". Both selections were conditional on the pre-launch privacy review.

If subject access to retained identification records is confirmed, deliver the verified person's permitted records in the same access export as their other data. This avoids a separate contributor handoff. The export must read through an explicitly authorized path, not through general permissions for moderation or public reads.

Keep the daily backup window for identification records only if the review accepts the possible loss of post-backup writes. Rehearse account closure after the last backup and before total server loss. This avoids introducing a second copy of the contact data without a demonstrated need. If the window is unacceptable, define recovery for the retained records separately from the content-free erasure journal.

These are the owner's preferred outcomes under the conditions offered, not an amendment to [ADR 0021](../decisions/0021-hosting-identification-data-retention.md) or a finding that a given recovery window meets the retention obligation.
