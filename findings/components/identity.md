# Identity component assessment

## Scope and contracts

{read: docs/specs/data-model/Account.md, docs/specs/data-model/SignInToken.md, docs/specs/data-model/IdentificationRecord.md, docs/specs/invariants.md, docs/specs/concurrency.md, docs/decisions/0003-email-magic-link-auth.md, docs/decisions/0036-create-accounts-at-first-sign-in.md, docs/decisions/0037-first-release-identification-records.md, docs/decisions/0021-hosting-identification-data-retention.md} A first successful single-use magic link creates the account; requests alone do not. Account timestamps are ordered and its state includes held closure. Content operations and closure write separate restricted identification records transactionally, with their original retention clocks. I15 requires no references and a restricted read path; I21 requires fresh proof for irreversible self-service; I22 requires the same sign-in response regardless of account existence; I23 requires keyed derived identifiers and token hashes. Concurrency requires database row locks, not advisory locks.

## Findings

### High: first sign-in violates the account timestamp constraint

{read: app/accounts/views.py, app/accounts/authentication.py, app/core/models.py, docs/specs/data-model/Account.md} The view captures `now` before redemption. `Account.created_at` uses `auto_now_add` during the later insert, while redemption sets `last_sign_in_at` to the earlier `now`. Thus a normal first redemption makes the last sign-in earlier than creation, contrary to Account constraint 1. The schema also permits null last sign-in and has no ordering constraint. The authentication tests use a future simulated redemption instant and do not test this ordering.

### High: account hold and inactivity lifecycle are missing

{read: app/core/models.py, app/accounts/views.py, app/accounts/retention.py, app/privacy_service/operations.py, docs/specs/data-model/Account.md, docs/specs/retention.md} Account has only a `restricted` boolean, not the specified held state. Closure rejects an active hold without recording held status; the account page cannot present closure-in-progress status or enforce held behavior. The daily retention implementation covers ephemeral records and parental expiry, not notice and deletion of inactive accounts that never submitted. This leaves both account lifecycle and storage-limitation requirements incomplete.

### High: self-service withdrawal and closure are unavailable

{read: app/accounts/privacy_views.py, docs/specs/deletion-lifecycle.md, docs/specs/invariants.md} `PRIVACY_FLOW_READY` is false and confirmation POST always returns 503. This fails closed rather than permitting an unverified destructive action, but contributors cannot complete the required self-service operations. The 15-minute sign-in alternative and a shared freshness primitive are not demonstrated by the inspected paths. I21's registry status should not be read as proof of end-to-end availability.

### High: hashing and locking conflict with the binding contracts

{read: app/accounts/authentication.py, app/accounts/rate_limits.py, app/accounts/privacy_views.py, docs/specs/data-model.md, docs/specs/invariants.md, docs/specs/concurrency.md} `lock_email` computes an unkeyed SHA-256 digest of normalized email to derive an advisory lock key. That is a derived identifier from a small input space and conflicts with the keyed-identifier rule; the advisory lock itself conflicts with the explicit ban on advisory locks. Rate limiting also uses advisory locks. Sign-in and withdrawal token hashes use unkeyed SHA-256, contrary to the literal I23 requirement for keyed token hashes, although these particular bearer tokens have high entropy. Lock keys are not persisted by this code, but this does not remove the contract mismatch.

### Medium: identification disclosure and privilege enforcement are incomplete

{read: app/core/identification.py, app/core/identification_retention.py, app/core/management/commands/check_identification_writer.py, app/core/models.py, docs/specs/data-model/IdentificationRecord.md} The record schema has no account, testimony or revision reference, and writes require an enclosing transaction. The writer privilege check can detect excessive access, but role separation depends on provisioned database grants, not the model or the check alone. The expiry command uses separate credentials, but no documented disclosure command was found in the inspected application paths for authority and subject-access requests. Deployment grants and actual access paths were not verified.

## Security and failure boundaries

{read: app/accounts/authentication.py, app/accounts/views.py, app/accounts/retention.py, app/privacy_service/operations.py, app/core/identification_retention.py, pyproject.toml} Django, PostgreSQL and psycopg are declared dependencies. Redemption locks and consumes the proof in one transaction; GET confirmation does not consume it. Issuance and rate limits commit together, but email is sent after commit: delivery failure leaves a token until cleanup. Closure deletes existing proofs under the same email lock; issuance after closure can start a new account. Restricted-store expiry uses a separately supplied connection and calendar intervals in UTC. These observations do not establish deployed role grants, mail delivery, backup recovery, or infrastructure logging behavior. The sign-in response uses one view and does not branch its rendered response on account existence, while mail language can vary based on stored preference; no timing-independence claim is made.

## Checks and readiness

{verified: uv run --locked --env-file .env pytest -q app/accounts/tests/test_authentication.py app/accounts/tests/test_web.py app/accounts/tests/test_rate_limits.py app/accounts/tests/test_retention.py app/core/tests/test_identification_constraints.py app/core/tests/test_identification_retention.py app/privacy_service/tests/test_account_closure.py} The bounded command exited 0: 42 passed. It exercised the selected existing tests, not the whole suite, real mail, deployed grants, operational cleanup scheduling, both orders of all concurrent conflicts, or the real site. No code was changed. The component is not ready for the stated contracts until the above lifecycle, availability and security mismatches are resolved and verified.
