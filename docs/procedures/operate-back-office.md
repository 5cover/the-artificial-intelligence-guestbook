# Operate the private back office

Readiness: Draft. Deployment-specific connection commands and recovery access must be filled in and tested before public collection.

## Inputs

The production SSH credentials and tunnel endpoint, moderator sign-in and TOTP, current work queue, [back-office contract](../specs/back-office.md), publishing rules, privacy request mailbox and live-service alerts.

## Steps

1. Read the operator account, host, back-office loopback port and local port from the deployment runbook. Open an SSH local forward with `ssh -N -L 127.0.0.1:<local-port>:127.0.0.1:<service-port> <operator>@<host>`, then visit `http://127.0.0.1:<local-port>/` in the local browser. Sign in with the moderator magic link and TOTP. If the tunnel or sign-in fails, use the deployment recovery procedure; never fall back to direct database editing. Verify the listener is not reachable on the public network before collection opens.
2. Review urgent reports and privacy exposure first, then ordinary submission and edit reviews. Open the case and inspect its current state and action history. For a held item, follow the illegal-content protocol before viewing any text.
3. Choose a named action. Read the target, version and public effect on the confirmation screen. For an edit, verify the revision displayed is still the one reviewed. Submit once; if the response is unclear, refresh the case rather than repeating the action blindly.
4. Check the resulting state and history. Resolve or assign every pending follow-up, including notifications and edition replacements. A failure remains open and is retried through the same case after its cause is corrected.
5. For a privacy email, record the actual receipt time even if it is unstructured. Use the template only as a reading aid. Verify authorship where needed, distinguish whether exposure must stop immediately from whether a full correction can wait, and send a written response within the applicable deadline.
6. Review the status summary for failed jobs, backup age, oldest pending request and disabled editions. Use external alerts to detect when the whole service is unavailable.

## Outputs and success

Each completed action has a matching state change and minimal case history. Failed or incomplete actions remain visible, with a next action. No routine operator task relies on handwritten SQL.
