# Recovery log key custody

{read: ../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md; ../../app/recovery_service/configuration.py} The journal decryption key must be available on the application server, with an independent recovery copy held separately; the backup decryption key remains offline. Runtime configuration supplies an age recipient but not an identity. Provisioning, independent recovery and key separation have not been established by this review. See the [typed recovery log review](typed-recovery-log.md) for storage, concurrency and replay gaps.
