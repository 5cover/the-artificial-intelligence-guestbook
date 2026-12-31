# Recovery risk frontier: historical assessment

{read: ../../docs/specs/deletion-lifecycle.md#recovery-risk-frontier; ../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md}
The owner accepted the first-release recovery risk frontier. Its current binding requirements and accepted limits are in the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#recovery-risk-frontier), with the typed recovery log and restore requirements under [Backups](../../docs/specs/deletion-lifecycle.md#backups) and [ADR 0022](../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md). This assessment is historical, not a second authority.

{read: ../../docs/specs/deletion-lifecycle.md#backups; ../../docs/specs/concurrency.md}
The earlier full-state-per-change format, predecessor digest chain and mandatory orphan-head adoption are not required by the selected design. The typed records preserve the public revision-number non-reuse objective without requiring a full-state head. They do not by themselves establish a storage protocol or its implementation.

{unverified}
This assessment does not verify a provider, restore drill, key custody, complete-log detection or legal compliance.
