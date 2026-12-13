# 0034. Use a private back office with case-based action history

Status: Accepted (2026-12-13)

Issue: #20, #33, #41

## Context

The specifications name moderation and privacy decisions but do not say how the custodian reaches them or checks that they succeeded. Handwritten production SQL would bypass domain rules and leave mistakes hard to reconstruct. A permanent, content-bearing audit log would conflict with deletion duties.

## Decision

Provide a small server-rendered back office in the application, reached through a documented SSH tunnel and protected by the moderator sign-in of ADR 0025, amended by [ADR 0040](0040-moderator-sign-in-without-email.md). The Django admin remains read-only for domain data. Every production change uses a named back-office action or a documented project command that calls the same domain operation. No routine task requires a handwritten SQL statement.

The workbench lists pending submissions and edits, reports, privacy requests, held testimonies, disabled editions and failed jobs. Each case shows its current state and a minimal history of actions: actor, time, target identifier, action, reason or request reference, success or failure, and outstanding follow-up. It links to existing moderation, notice, withdrawal and edition records. It does not copy testimony text, secrets, email bodies or erased values into history. A failed action remains visible; retry is a new attempt on the same case. A decision is bound to the exact candidate revision reviewed and refuses a stale candidate. Destructive actions show their target and expected effects before confirmation.

The dashboard may show queue age, backup freshness, recent job failures and disabled editions. External alerts remain necessary because an unavailable application cannot report its own outage. The [back-office specification](../specs/back-office.md) defines the operator paths and checks.

## Consequences

This refines ADR 0025: no universal permanent audit log is introduced, but every consequential operation has a usable case history for its appropriate retention period. History need not make every action reversible; it must distinguish an attempted action from a completed state change.
