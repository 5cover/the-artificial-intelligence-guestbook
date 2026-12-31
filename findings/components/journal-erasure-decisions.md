# Recovery erasure-scope decision packet

This packet is nonbinding. It presents choices for the owner, not authorization to change policy, specifications or code. It builds on the [scope assessment](journal-erasure-scopes.md) and the independent [journal storage assessment](recovery-journal.md). An approach that changes a binding document needs the appropriate approval and amendment; constitution changes require explicit owner approval. No option permits keeping erased values in the journal, ignoring a hold, undoing a later lawful edit, or reopening after an unreplayable journal.

## Existing boundaries

The [backup rules](../../docs/specs/deletion-lifecycle.md#backups) require a content-free journal covering all erase-order operations, narrower corrections, account closures, closed illegal-content files and secret purges; recovery replays it before reopening, preserves restrictions and allocation floors, and remains offline if it cannot verify or replay. The [secret-purge decision](../../docs/decisions/0028-purge-secret-bearing-revisions.md) requires all affected retained bodies and fields to be purged without rewriting the contributor's text. The [closed-file decision](../../docs/decisions/0022-restore-journal-and-closed-case-deletion.md) permits retention only of selected evidence for a specific preservation duty or concrete claim. These are project rules, not a fresh legal opinion.

A field selector is metadata naming a precise field or other target, without the removed value. It is not authorization to erase a larger scope. For example, a selector for one revision's `prediction` must not erase a later revision's `prediction` merely because the field name is the same. Revision fields also include body, identity, authorship, summary and structured values; their dependencies matter, such as clearing language and identity when a body is erased ([Revision](../../docs/specs/data-model/Revision.md)).

## Owner decisions

### Exact correction and purge scope

**Scope:** Recovery of corrections and secret purges at revision, field, structured-element and derived-copy level, including a correction affecting parental-path editions but not the current self-consented version. The authorized operation and all affected copies must be identified independently of the removed value.

- **Exact whole-field targets:** Name each affected revision, field and exact copy; for purge, apply the existing rule that affected bodies and fields are purged, with dependent fields handled according to the data model. For narrower correction, use a whole-field effect only when that is the authorized correction. This is straightforward to verify but cannot by itself replay an authorized sub-field correction. If the target or its history cannot be verified, recovery remains blocked and affected output unavailable. Specifying a vocabulary and semantics clarifies the binding specification; using broader erasure without authorization would change policy and is not included.
- **Exact sub-field targets:** Define stable content-free element identities or positions tied to an exact immutable revision and a checked source state, plus explicit effects for each copy. This can preserve unaffected material, but offsets and structured identities may not survive edits or changed serialization; if the identity or source state does not match, do not apply it and keep recovery blocked. Whether a particular selector is truly content-free needs review. Adding general substring rewriting for a purge would conflict with the existing no-rewrite rule; a different correction mechanism would need binding specification and possibly policy changes, assessed against the constitution and ADRs.
- **Safe replacement or omission for an authorized correction:** Recover a separately approved safe replacement, or omit the affected testimony from an edition as the existing privacy-revision rules allow. This avoids reconstructing removed content but can reduce availability or leave an edition incomplete. If neither a verifiable safe replacement nor an authorized omission can be produced, keep the affected artifact unavailable and apply the journal replay gate. This needs specification of the scope and provenance of each effect, not an assumption that omission authorizes wider deletion from the live record.

**Decision needed:** Which correction scopes and effects should the project support, including sub-field cases, and what explicitly authorized handling applies when exact replay cannot be performed? Whole-field purge remains governed by ADR 0028; a new broader or rewriting policy cannot be inferred from this choice.

### Closed-case boundary and preserved evidence

**Scope:** Illegal-content notice, moderation file, constituent records, copies including mailbox copies, and separately held selected evidence. Identification records retain their independent clocks.

- **Enumerated membership and exclusions:** Record exact typed identifiers for file members and separately identify evidence excluded under a recorded basis, scope and review or expiry date. This is auditable per object but depends on a complete inventory and durable identity across snapshots and external mailboxes. An incomplete inventory or uncertain preservation state blocks replay and keeps restrictions in place; missing mailbox capability cannot be treated as deletion. Formalizing membership and external replay requires binding specification or procedure detail, not a relaxation of ADR 0022.
- **Bounded case container:** Define a machine-addressable case boundary and place selected evidence outside it in a separately identified restricted store. This simplifies bulk deletion but requires every relevant copy to be assigned and independently managed. An unassigned copy or unavailable evidence store defeats completeness and blocks recovery. The container and separation need specification and operational design; changing what is retained or the exceptions would require policy approval.

**Decision needed:** Adopt an explicit case boundary and evidence-custody model, including who verifies preservation status during recovery and how mailbox copies are reconciled. The existence or extent of a legal duty in a particular case is not determined here.

### Identification evidence after total server loss

**Scope:** Account, create, edit and delete identification records made after the restored snapshot, including account-only closure after a lost post-snapshot contribution. The existing model includes email and event times, separates these records from active accounts and prohibits using them for sign-in or moderation ([IdentificationRecord](../../docs/specs/data-model/IdentificationRecord.md)). Their retention clocks must not restart.

- **Independent restricted durable store:** Persist required identification records independently of the application snapshot with appropriate access, original timestamps, retention and recovery controls. This improves recovery depth but creates another sensitive-data store and custody obligation. An unavailable, incomplete or unverifiable store leaves required evidence unavailable and prevents satisfying the existing reopening check. The journal remains content-free. Store location, atomicity and privacy controls require binding design and review; changes to retention purposes or periods require policy approval.
- **More frequent independently recoverable snapshots or transactional replication:** Preserve the existing restricted store through another recovery mechanism. This reduces the gap only to the recovery point actually demonstrated; periodic snapshots alone cannot ensure zero post-snapshot loss. A missing or stale replica loses evidence and prevents satisfying the reopening check. Atomicity, independent custody and recovery-point guarantees need specification and verification; any policy change requires approval.
- **Accept the recovery gap and keep service offline when evidence is missing:** This avoids a new store but may make recovery impossible until evidence is independently recovered or the applicable obligations are resolved. It does not satisfy the existing requirement to keep required records available and is not a decision to fabricate them or automatically reopen. Any proposal to change that requirement or retention policy needs owner approval and legal assessment, not an inference from this packet.

**Decision needed:** Choose the evidence recovery architecture and its required recovery point, after assessment of sensitive-data custody and applicable obligations. Do not copy erased account values into the erasure journal.

### Editions and approved safe replacements

**Scope:** Hosted packages affected by withdrawals, secret purges and narrower corrections, including parental-edition-only corrections, their complete membership mapping, release state and approved replacement provenance.

- **Independently recoverable safe approved replacements:** Retain only separately authorized safe material and its approval and edition provenance in independently recoverable custody, with retention and access rules. This may restore editions sooner but adds storage and verification duties; it must not preserve erased material. If the replacement, approval or membership cannot be verified, keep the affected artifact unavailable and do not claim replay complete. A new retention or custody rule needs binding specification and potentially policy approval.
- **Omit and rebuild:** Recover the affected edition membership and rebuild a privacy revision omitting the affected testimony where omission is authorized by the existing [privacy-revision rules](../../docs/specs/deletion-lifecycle.md#privacy-revisions-of-editions). This reduces dependence on replacement content but loses that testimony from the affected edition and requires a verifiable edition source and release process. If membership, safe source or authorization cannot be established, the artifact remains unavailable and the replay gate applies. Exact rebuild and verification details need binding specification; changing edition policy needs approval.

**Decision needed:** Select the custody and recovery approach for approved safe replacements and edition membership, including which omissions are authorized and who verifies release. A journal entry naming an edition does not itself contain a safe replacement.

## Mechanical design after decisions

Once authorization and the choices above are settled, exact operation IDs, stable unambiguous target IDs, idempotent application, original effective times where clocks depend on them, allocation floors, complete affected-copy inventory, verification of current holds and later lawful edits, and fail-closed reconciliation are implementation and specification-detail work within the existing boundaries. The [scope assessment](journal-erasure-scopes.md) gives the per-operation metadata, including the distinction between published withdrawal and never-published erasure. These details do not authorize a wider effect, select a retention policy or resolve a missing evidence source.

The independent [storage assessment](recovery-journal.md) identifies unresolved storage and recovery verification gaps. A scope decision does not prove current log completeness or authorize reopening.

## Verification and limits

This packet is based on reading the linked project sources and the existing implementation README, not a recovery test, provider verification, mailbox inspection or legal opinion. The public Project metadata was accessible using `gh project view 23 --owner 5cover --format json`; that query did not examine individual item status. The alternatives describe failure losses and required decisions, not tested designs.
