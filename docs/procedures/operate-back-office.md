# Operate the private back office

Readiness: Draft. Deployment-specific connection commands and recovery access must be filled in and tested before public collection.

## Inputs

The production SSH credentials and tunnel endpoint, moderator account name and TOTP device or passkey, with recovery codes, current work queue, [back-office contract](../specs/back-office.md), publishing rules, privacy request mailbox and live-service alerts.

## Steps

1. Read the operator account, host, back-office loopback port and local port from the deployment runbook. Open an SSH local forward with `ssh -N -L 127.0.0.1:<local-port>:127.0.0.1:<service-port> <operator>@<host>`, then visit `http://127.0.0.1:<local-port>/` in the local browser. Sign in with the moderator account name and a TOTP code or passkey; no email is involved. If the tunnel or sign-in fails, use the deployment recovery procedure; never fall back to direct database editing. Verify the listener is not reachable on the public network before collection opens.
2. Work through the "To do" tab in its [priority order](../specs/back-office.md#layout), from the top. Open the card and inspect its current state and history. For a held item, follow the illegal-content protocol before viewing any text.
3. Choose a named action; it is staged in the session tray. Apply an urgent action, such as a quarantine, purge or hide, at once. At the end of the session, read each staged action's target, version and effect, then apply the tray ([applying decisions](../specs/back-office.md#applying-decisions)).
4. Read the result screen. For each failure, follow the next step it names; a failed action changed nothing and can be retried. Check the resulting state and history. Resolve or assign every pending follow-up, including notifications and edition replacements. A failure remains open and is retried through the same case after its cause is corrected.
5. For a privacy email, record the actual receipt time even if it is unstructured. Use the template only as a reading aid. Verify authorship where needed, distinguish whether exposure must stop immediately from whether a full correction can wait, and send a written response within the applicable deadline.
6. Review the status summary for failed jobs, backup age, oldest pending request and disabled editions. Use external alerts to detect when the whole service is unavailable.

## Outputs and success

Each completed action has a matching state change and minimal case history. Failed or incomplete actions remain visible, with a next action. No routine operator task relies on handwritten SQL.
