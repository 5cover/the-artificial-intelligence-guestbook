# 0022. Keep the erasure journal off-server and delete closed illegal-content files

Issue: #16, #18, #33, #41

## Context

A database table or a file on the application server can disappear with the server. A copy inside a database snapshot cannot know about erasures made after that snapshot. Illegal-content files also contain personal data that should not be kept after the case has served its purpose.

## Decision

1. The authoritative erase-on-restore journal lives in encrypted object storage with the backup provider selected in [ADR 0015](0015-backups-and-transactional-email.md), separate from the backup snapshots and recoverable without the application server. It is neither a database table nor a file in Git. Any local prototype file is not the deployment journal.
2. An erasure is not complete until the journal records it durably. Restore uses the current journal, not one from the restored snapshot, and stays offline if the journal cannot be verified or replayed. The journal records internal target identifiers, the restrictions in force and the public-ID high-water mark, never erased values.
3. The journal also retains the public-ID high-water mark and the visibility restrictions in force, so that a restore cannot reuse an ID or republish a testimony hidden after the backup. A restore replays the journal state, which is idempotent, before opening public access. An entry whose authorization or scope the custodian doubts is investigated by the custodian, and its restriction is kept until the investigation is resolved. A missing, unverifiable or unreplayable journal blocks reopening rather than being treated as success. The journal is limited to recovery metadata and is not a copy of the case database.
4. There is no routine retention of illegal-content notices and moderation files once the case and any applicable review period are over. Delete the file unless a specific legal preservation duty or concrete legal claim requires selected evidence. Restrict access to that evidence, record the basis, scope and review or expiry date, and delete it when no longer needed. Anonymous reporting totals may remain. The statutory identification-data clocks in [ADR 0021](0021-hosting-identification-data-retention.md) are separate.
5. Journal writers use a journal decryption key available on the application server, separate from the backup decryption key. An independent recovery copy of the journal key is kept separately from the server so that the journal can be recovered after total server loss. The backup decryption key remains offline under [ADR 0015](0015-backups-and-transactional-email.md).

## Consequences

Compromise of the application server can expose the journal decryption key and the journal metadata accessible to it, but does not by itself expose the offline backup decryption key. Deployment must configure journal access independently of the application server and demonstrate recovery after total server loss. See the [deletion lifecycle](../specs/deletion-lifecycle.md) for coverage and replay, and the [retention schedule](../specs/retention.md) for case closure.
