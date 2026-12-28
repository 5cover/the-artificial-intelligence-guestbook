# 0022. Keep the erasure journal off-server and delete closed illegal-content files

Status: Accepted (2026-11-29)

Issue: #16, #18, #33, #41

## Context

A database table or a file on the application server can disappear with the server. A copy inside a database snapshot cannot know about erasures made after that snapshot. Illegal-content files also contain personal data that should not be kept after the case has served its purpose.

## Decision

1. The authoritative erase-on-restore journal lives in encrypted object storage with the backup provider selected in [ADR 0015](0015-backups-and-transactional-email.md), separate from the backup snapshots and recoverable without the application server. It is neither a database table nor a file in Git. Any local prototype file is not the deployment journal.
2. An erasure is not complete until its replay instruction is durable. Restore uses the current journal, not one from the restored snapshot, and stays offline if the journal cannot be verified or replayed. The journal records targets and operations, not erased values.
3. The journal also retains the public-ID high-water mark and post-snapshot visibility restrictions needed to prevent a restore from reusing an ID or republishing a testimony hidden after the backup. A restore reconciles these before opening public access. Established instructions are replayed idempotently; an instruction whose authorization, scope or outcome is ambiguous is investigated and reconciled by the custodian, not automatically treated as committed or abandoned. A missing, incomplete or unverifiable journal or unresolved required instruction blocks reopening rather than being treated as success. The journal is limited to recovery metadata and is not a copy of the case database.
4. There is no routine retention of illegal-content notices and moderation files once the case and any applicable review period are over. Delete the file unless a specific legal preservation duty or concrete legal claim requires selected evidence. Restrict access to that evidence, record the basis, scope and review or expiry date, and delete it when no longer needed. Anonymous reporting totals may remain. The statutory identification-data clocks in [ADR 0021](0021-hosting-identification-data-retention.md) are separate.

## Consequences

Deployment must configure journal access independently of the application server and demonstrate recovery after total server loss. See the [deletion lifecycle](../specs/deletion-lifecycle.md) for coverage and replay, and the [retention schedule](../specs/retention.md) for case closure.
