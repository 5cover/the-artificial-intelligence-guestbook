# 0022. Keep the erasure journal off-server and delete closed illegal-content files

Issue: #16, #18, #33, #41

## Context

A database table or a file on the application server can disappear with the server. A copy inside a database snapshot cannot know about erasures made after that snapshot. Illegal-content files also contain personal data that should not be kept after the case has served its purpose.

## Decision

1. One authoritative, encrypted recovery log is kept with the backup provider selected in [ADR 0015](0015-backups-and-transactional-email.md), separate from backup snapshots and independently recoverable without the application server. It is neither a database table nor a file in Git. Any local prototype file is not the deployment log.
2. The log contains typed recovery records for authorized erasures and their target and scope, protective restrictions and their lifting, public testimony ID allocations, and public revision-number allocations. It includes account-only and closed-case targets when applicable. It contains only the facts needed for recovery, never testimony text, erased values or account email. Erasure is not complete until its record is durable; protective and allocation records are durable before the protected action is acknowledged or exposed.
3. Restore is offline and reconciles the independently recovered log with the restored database before reopening. The custodian investigates ambiguous authorization, scope or holds and retains applicable restrictions. Missing, unreadable or known-incomplete recovery information blocks the affected action and, where safe public operation cannot be established, reopening. Storage and operational evidence can establish only a bounded confidence that the available log is current, not detect every silent omission. See the [deletion lifecycle](../specs/deletion-lifecycle.md#backups) for retention, timing and recovery.
4. There is no routine retention of illegal-content notices and moderation files once the case and any applicable review period are over. Delete the file unless a specific legal preservation duty or concrete legal claim requires selected evidence. Restrict access to that evidence, record the basis, scope and review or expiry date, and delete it when no longer needed. Anonymous reporting totals may remain. The statutory identification-data clocks in [ADR 0021](0021-hosting-identification-data-retention.md) are separate.
5. Journal writers use a journal decryption key available on the application server, separate from the backup decryption key. An independent recovery copy of the journal key is kept separately from the server so that the journal can be recovered after total server loss. The backup decryption key remains offline under [ADR 0015](0015-backups-and-transactional-email.md).

## Consequences

Compromise of the application server can expose the journal decryption key and the journal metadata accessible to it, but does not by itself expose the offline backup decryption key. Deployment must configure journal access independently of the application server and demonstrate recovery after total server loss. See the [deletion lifecycle](../specs/deletion-lifecycle.md) for coverage and reconciliation, and the [retention schedule](../specs/retention.md) for case closure.
