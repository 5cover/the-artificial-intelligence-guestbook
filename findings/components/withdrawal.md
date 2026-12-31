# Withdrawal and account closure component review

This is a nonbinding, provisional component assessment. The runtime paths are incomplete and this review does not authorize fixes or changes to specifications.

## Contract and boundary

The [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#testimony-withdrawal-procedure) requires verified, irreversible withdrawal to disable affected hosted editions, journal erasure before commit, erase content and identity in the specified order, publish a content-free tombstone and withdrawal list, correct controlled copies, and eventually retain only minimal completion evidence. [WithdrawalRequest](../../docs/specs/data-model/WithdrawalRequest.md) requires at most one open request per testimony and a detached testimony at completion. [Concurrency](../../docs/specs/concurrency.md#lock-order) orders account, testimony, withdrawal request and other lifecycle rows before the edition gate. [Invariants I3, I12, I13, I21 and I23](../../docs/specs/invariants.md) cover terminal tombstones, propagation and journal ordering, safe restore, recent authentication and keyed hashes.

The component exposes request and verification operations, local published-testimony erasure, account closure and parental restriction, plus journal adapters. The caller authenticates and delivers proof; journal callbacks must independently persist evidence. Verification blocks affected releases in the database, and erasure is a separate transaction. The journal adapter must own the outer commit boundary, then confirms the committed action independently. These contracts do not themselves implement the full contributor workflow, hosted replacement, or restore reopening gate.

## Findings

### Critical: the request-to-completion workflow is not available

[Contributor request POST](../../app/accounts/privacy_views.py) returns 503 while `PRIVACY_FLOW_READY` is false, and confirmation POST always returns 503. [Parental withdrawal POST](../../app/accounts/parent_views.py) is also closed. The local operations stop at erasure and journal confirmation: no operation sets `completed_at`, clears the completed request to minimal evidence, verifies all public derivatives, schedules or completes hosted revisions, or sends the specified completion confirmation. Thus the closed entry points avoid falsely claiming success, but do not deliver immediate self-service withdrawal, account closure or receipt-based parental withdrawal. I12 and I21 cannot be established end to end. The [recovery README](../../app/recovery_service/README.md) separately identifies missing full reopening and recovery controls.

### High: erasure does not implement the required reference-clearing order

[`_erase_published_payload`](../../app/privacy_service/operations.py) removes revision rows after reducing consent, but does not clear `ModerationRecord.testimony` or `Revision.review_record`, nor the request's testimony reference. The submitted-testimony branch likewise deletes the testimony without clearing moderation references explicitly. The existing model uses nullable moderation references, but published tombstones retain their moderation link; the required erase order clears it unless an open case or hold requires it. This is a retained linkage and the required case-based exception is not checked. The request remains linked after local erasure, which is not yet a completed request, but cannot become conformant completion until the link and managed fields are cleared. The test suite exercised does not establish this lifecycle cleanup.

### High: open requests are neither unique nor reused

[WithdrawalRequest model constraints](../../app/privacy_service/models.py) have no partial unique constraint for an open testimony request, and [`request_withdrawal`, `request_account_closure` and parental withdrawal](../../app/privacy_service/operations.py) create new rows rather than returning an existing open request. The latter is in [parental.py](../../app/privacy_service/parental.py). Competing or repeated requests can leave multiple independent requests and proofs, contrary to the model and concurrency contract; interactions between scopes, proofs, completion and recovery are not resolved by the specified single-request mechanism.

### High: lock and journal serialization differ from the binding contract

[`verify_withdrawal`, `erase_published_testimony` and `close_account`](../../app/privacy_service/operations.py) lock the single edition gate before account, testimony and request; published erasure also takes request before testimony. [Parental withdrawal](../../app/privacy_service/parental.py) starts with the gate too. This reverses the specified order and serializes unrelated withdrawals on a shared gate. [ErasureJournal.prepare](../../app/recovery_service/erasures.py) takes a PostgreSQL advisory lock, while the specification calls for a journal row lock and prohibits advisory schemes. A deadlock is possible when these paths are combined with a path acquiring the same locks in the prescribed opposite order; this review did not reproduce a deadlock or establish such a competing path. A passing activation race test does not establish the specified complete lock ordering.

### High: legal-hold closure state and resumption are incomplete

[`close_account`](../../app/privacy_service/operations.py) raises `ErasureUnavailable` for an active hold. [Account](../../docs/specs/data-model/Account.md) instead requires the active account to enter `held`, preserve the pending closure, and resume after the hold ends, with special treatment of restricted accounts. The [prototype Account model](../../app/core/models.py) has a restriction boolean but no held state. The hold test checks only that deletion and journal preparation are refused, not the required state or resumption. The block is protective, but does not satisfy the full closure lifecycle.

### Medium: token hashing does not satisfy I23

[Withdrawal issuance and verification](../../app/privacy_service/operations.py), [the confirmation view](../../app/accounts/privacy_views.py), and [parental withdrawal](../../app/privacy_service/parental.py) use raw SHA-256 token digests rather than the keyed token-hash mechanism required by I23. The issued self-service tokens use `token_urlsafe(32)`, so this observation does not imply a practical small-input dictionary attack on those tokens. It is a contract and mechanism mismatch, and the protection of each token source still needs separate review.

### Medium: local stage state is not completion evidence

[WithdrawalRequest](../../app/privacy_service/models.py) stores additional account and internal target locators, scope, request and verification times, and stage flags. They are useful to the current incomplete workflow, but [the lifecycle](../../docs/specs/deletion-lifecycle.md#testimony-withdrawal-procedure) requires completion evidence to contain only `public_id` and `completed_at` with no account link. No completion or retention path was found in the reviewed component. This is a pending data-minimization requirement, not evidence that a completed request currently violates it: no completed request is produced here.

## Security and ownership observations

The proof is scoped to the exact request, testimony, account and scope; the stored proof is consumed once and expires in 15 minutes. A journal-prepare failure rolls back verification, and a failed post-commit erasure confirmation leaves a blocked request and retryable local stage. These properties depend on callers satisfying the callback contracts; accepting arbitrary callbacks is not proof of durable storage. The production-facing confirmation paths are closed, so no complete freshness claim follows from the local proof tests. Blocked database release state is not itself proof that an independently hosted file is inaccessible. Actual provider durability, restore isolation and external copies were not verified.

## Checks and freeze readiness

`uv run --locked --env-file .env pytest app/privacy_service/tests app/recovery_service/tests/test_erasures.py app/recovery_service/tests/test_privacy.py -q` exited 0: 38 passed in 7.30 seconds. This bounded suite checks local request and proof handling, release races, failure and retry cases, legal-hold refusal, and selected withdrawal and closure replay scenarios. It does not prove complete public withdrawal, all erase-order references, real hosted artifacts, production provider behavior, a restore drill, complete lifecycle lock ordering, or release readiness.

The [public Project](https://github.com/users/5cover/projects/23) was queried with `gh project item-list 23 --owner 5cover --limit 100 --format json`; its prototype audit item #48 was In Progress at review time. The query was limited to 100 items.

**Provisional assessment: not ready to freeze as a complete withdrawal and closure component.** The fail-closed entry points and recoverable local stages are building blocks worth retaining for further assessment, but the findings above and independent recovery and hosted-copy controls must be resolved and tested before an end-to-end readiness claim.
