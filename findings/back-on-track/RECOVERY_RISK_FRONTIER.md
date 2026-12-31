# Recovery risk frontier

{read: ../../docs/specs/deletion-lifecycle.md#recovery-risk-frontier; ../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md}
The first-release recovery risk frontier and accepted limits are in the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#recovery-risk-frontier), with the typed recovery log and restore requirements under [Backups](../../docs/specs/deletion-lifecycle.md#backups) and [ADR 0022](../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md).

{read: ../../docs/specs/deletion-lifecycle.md#backups; ../../docs/specs/concurrency.md}
The typed log must preserve public revision-number allocation floors. The storage and write method still require selection and testing.

{unverified}
This assessment does not verify a provider, restore drill, key custody, complete-log detection or legal compliance.
