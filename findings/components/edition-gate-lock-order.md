# Edition gate lock-order inventory

## Scope

{read: ../../docs/specs/concurrency.md; ../../app/archive_service/capture.py; ../../app/privacy_service/operations.py; ../../app/recovery_service/restore.py}
The binding lifecycle lock order ends in the edition gate. The prototype instead uses a single `EditionGate` row, normally row 1, for publication, protection, edition handoff and some public reads. This is a source inventory and migration analysis, not an authorization to change binding documents or a proof of a replacement protocol. No database was accessed in this investigation.

## Direct acquisition inventory

{verified: rg -n 'EditionGate.objects.select_for_update' app}
The search found 29 direct production acquisition sites. The table groups every site by enclosing function. Test-only acquisitions and gate creation migrations are excluded. Explicit row locks are named below; writes and deletes can acquire additional database locks, and this table does not claim to enumerate all implicit PostgreSQL locks. Notification completion and retry lock existing service cases before outbox rows; guarded case deletion has been tested, but unguarded collector deletion remains unproven and potentially inverted.

{read: ../../app/archive_service/views.py; ../../app/archive_service/capture.py; ../../app/recovery_service/restore.py; ../../app/reports/operations.py; ../../app/accounts/submission_views.py; ../../app/core/moderation.py; ../../app/core/operations.py; ../../app/privacy_service/operations.py; ../../app/privacy_service/parental.py; ../../app/guestbook/parental_expiry.py}

Component|Direct gate acquisitions|Locks or work after gate
---|---|---
`archive_service.views`|`_read`, `listing`, `testimony_index`, `withdrawals_data`|Public projection and related multi-query reads. No explicit lifecycle row lock in these functions.
`archive_service.capture`|`capture_edition`|Second durable transaction rechecks snapshot membership, eligibility and withdrawal list, then creates candidate and membership. The first transaction is a separate read-only repeatable-read snapshot.
`recovery_service.restore`|`restore_parental_edition_restrictions`|Locks and updates releases.
`recovery_service.restore`|`contain_recovered_restrictions`|Locks recovery cases, accounts, testimonies and releases while processing multiple records.
`recovery_service.restore`|`replay_completed_testimony_withdrawals`|Locks testimonies and applies recovered erasure and release restrictions.
`recovery_service.restore`|`replay_completed_account_closures`|Locks accounts and testimonies and applies recovered erasure and release restrictions.
`reports.operations`|`submit_report`, `confirm_report`|Locks testimony; confirmation also locks pending report.
`accounts.submission_views`|`_submit_private_edit`|Locks account and testimony, then calls `submit_edit`, which reacquires the gate.
`core.moderation`|`return_candidate`, `open_hold`, `schedule_refusal`, `register_appeal`, `cancel_scheduled_decision`, `apply_due_refusal`|Locks testimony and changes moderation, candidate or related rows; the refusal path deletes dependent rows and testimony.
`core.operations`|`approve_candidate`, `confirm_parental_authorization`, `expire_parental_request`|Locks testimony, checks current candidate or request, and changes lifecycle rows.
`core.operations`|`set_contributor_hiding`, `submit_edit`|Locks account and testimony, checks restrictions and changes visibility or candidate state.
`privacy_service.operations`|`verify_withdrawal`|Locks account when applicable, testimony, withdrawal request and confirmation; records restriction and blocks releases.
`privacy_service.operations`|`erase_published_testimony`|Locks withdrawal request before testimony, then erases payload; its journal callback can also lock testimony.
`privacy_service.operations`|`close_account`|Takes email lock, account, testimony and withdrawal request; deletes or modifies dependent rows and records erasure.
`privacy_service.operations`|`activate_edition`|Locks release, rechecks member eligibility, verifies and records artifact, then publishes.
`privacy_service.parental`|`withdraw_parental_authorization`|Resolves a testimony ID, locks testimony and consent, creates a withdrawal request and blocks affected releases.
`guestbook.parental_expiry`|`expire_and_notify`|Locks testimony and calls `expire_parental_request`, which reacquires the gate; queues an outcome in the outer transaction.

## Constraints on conversion

{inferred: inventory and concurrency spec above (read); PostgreSQL row-lock contention}
Changing one gate-first writer to testimony-first while another still takes gate then testimony creates a possible cycle: the first holds testimony and waits for gate, while the second holds gate and waits for that testimony. Nested callers must be converted with their callees; moving only the inner acquisition does not change the outer order. The account-closure email lock, recovery cases, confirmation and pending-report rows, release rows, outbox writes, foreign-key checks and cascades also require explicit ordering analysis beyond the named lifecycle locks. Multiple-row recovery operations need a deterministic order within each row type, not merely a type-level order. The existing specification does not assign all these ancillary rows an explicit position.

{read: ../../app/archive_service/capture.py; ../../app/privacy_service/operations.py; ../../app/privacy_service/parental.py; ../../app/recovery_service/privacy.py; ../../app/archive_service/views.py}
The gate is more than a mutex around explicit row locks. Capture uses it to keep eligibility, membership and withdrawal-list rechecks stable through candidate creation. Activation uses it to exclude a restriction between member checks and publication. Verification's independent journal preparation identifies the affected baseline and editions within the same protected transaction. Parental withdrawal has a distinct editions-only path for a self-consented current baseline. Public readers use it around multi-query projections. Moving or removing the gate without equivalent synchronization can lose any of these guarantees. A snapshot alone does not serialize a later write or protect the handoff.

{inferred: concurrency spec (read); inventory (read); capture and activation behavior (read)}
The specified per-edition gate is not the current singleton. A replacement must define how a restriction discovers and locks every affected edition without racing membership creation, how it rechecks the affected set after locks, and how concurrent captures and activations interact. The present review does not establish such a protocol or a safe mixed-version deployment. Global withdrawal-list consistency is a further dependency because different testimonies can change that list. Replacing the gate with locks on only the snapshot's selected testimonies is insufficient to establish stability of the whole list.

## Implementation sequence and acceptance boundary

{inferred: source and specification cited above (read)}

1. Enumerate lock acquisition through all callers, callbacks, ORM writes, cascades and database triggers, including the email and recovery paths; establish deterministic ordering and stale-target rechecks. Specify an offline or quiesced cutover that prevents old gate-first and new row-first transactions from overlapping, unless a separately proven compatibility protocol is provided. A normal rolling mix is not justified by this inventory.
2. Define and test the edition-membership discovery and restriction protocol, including the capture snapshot-to-candidate handoff, release activation, exact affected-edition journal preparation, and the withdrawal-list handoff. Preserve fail-closed behavior on stale membership and failed journal preparation. Establish how a per-edition gate is created and locked without missing a concurrent candidate.
3. Convert the mutually intersecting lifecycle, moderation, report, account, notification and privacy paths together with nested callers, then the edition and recovery paths under the same coherent protocol. Re-read state after taking all relevant locks. Preserve the editions-only parental path and all existing protection identities. Do not treat the conversion order in this list as permission to deploy incomplete stages.
4. Exercise each conflicting pair with two PostgreSQL connections and injected pauses in both orders, checking no deadlock and correct winner behavior. Include distinct-testimony progress, account closure and email contention, nested callers, withdrawal versus capture and activation, simultaneous capture and parental restrictions, multi-record recovery, rollback, and durable-journal callback failure. Verify public read consistency and exact protection removal independently.
5. Rehearse fresh and restored-existing-history migrations, backfill, and rollback without losing restrictions created during or after cutover. Verify SQL public views and every decision-time predicate against the same protection state. Only deploy the coordinated change after these checks and the separate rollout prerequisites are satisfied.

{unverified}
No implementation, regression test, database migration, production role check, rollout or restore rehearsal was performed. The sequence identifies necessary work, not a proven sufficient design. This inventory does not assess board status or prove that dynamically constructed locks, database triggers or all indirect transaction callers are exhausted.
