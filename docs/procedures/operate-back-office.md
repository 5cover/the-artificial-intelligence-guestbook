# Operate the private back office

Readiness: Draft. Deployment-specific connection commands and recovery access must be filled in and tested before public collection.

## Inputs

The production SSH credentials and tunnel endpoint, moderator account name and TOTP device or passkey, with recovery codes, current work queue, [back-office contract](../specs/back-office.md), publishing rules, privacy request mailbox and live-service alerts.

## Steps

1. Read the operator account, host, back-office loopback port and local port from the deployment runbook. Open an SSH local forward with `ssh -N -L 127.0.0.1:<local-port>:127.0.0.1:<service-port> <operator>@<host>`, then visit `http://127.0.0.1:<local-port>/` in the local browser. Sign in with the moderator account name and a TOTP code or passkey; no email is involved. If the tunnel or sign-in fails, use the deployment recovery procedure; never fall back to direct database editing. Verify the listener is not reachable on the public network before collection opens.
2. Work through the "To do" tab in its [priority order](../specs/back-office.md#layout), from the top. Open the card and inspect its current state and history. For a held item, follow the illegal-content protocol before viewing any text.
3. Choose a named action; it is staged in the session tray. Apply an urgent action, such as a quarantine, purge or hide, at once. At the end of the session, read each staged action's target, version and effect, then apply the tray ([applying decisions](../specs/back-office.md#applying-decisions)).
4. Read the result screen and check the resulting state and history. For a failed or interrupted action, inspect its current step, recorded evidence and external outcome before deciding whether a retry is safe. If the outcome is uncertain, investigate through the same case and keep protective blocks in place. Resolve or assign every pending follow-up, including notifications and edition replacements. Do not claim completion until the required effects are established.
5. For a privacy email, record the actual receipt time even if it is unstructured. Use the template only as a reading aid. Verify authorship where needed, distinguish whether exposure must stop immediately from whether a full correction can wait, and send a written response within the applicable deadline.
6. Review the status summary for failed jobs, backup age, oldest pending request and disabled editions. Use external alerts to detect when the whole service is unavailable.

## Outputs and success

Each completed action has a matching state change and minimal case history. Failed or incomplete actions remain visible, with a next action. No routine operator task relies on handwritten SQL.

## Investigate interrupted work

Keep affected output blocked and the case open. Read the recorded operation, current step and last established outcome; the step may have completed before its progress was recorded. Inspect the relevant database state and, where applicable, the independent journal, hosting control and provider receipts. Do not assume that a missing completion record means an external action did not happen, or that a request lost before independent recording can be recovered from an older backup.

Choose an action based on the evidence and the applicable authorization and hold: establish and record a completed result, retry a step only if its effects and repeatability are understood, or leave it blocked and investigate further. Use documented domain operations rather than direct database edits. Record the evidence, uncertainty, chosen action and remaining follow-up without retaining erased content. Do not describe a withdrawal as completed until its specified completion conditions are met. For a restore, also follow the isolation and reopening requirements in the [recovery rehearsal](rehearse-recovery-and-deletion.md) and [deletion lifecycle](../specs/deletion-lifecycle.md#backups).
