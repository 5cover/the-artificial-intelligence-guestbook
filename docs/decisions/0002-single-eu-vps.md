# 0002. Host on a single self-managed EU VPS

Issue: #9

## Context

Personal data must stay in the EU, and preferably with a provider not subject to non-EU extraterritorial access ([founding plan: GDPR and privacy rights](../plans/main.md#gdpr-and-privacy-rights)). The custodian is one person ([founding plan: Continuity](../plans/main.md#continuity)). A French PaaS with managed PostgreSQL was rejected: it lowers the patching burden, but costs more and couples the project to a platform.

## Decision

Production runs on one self-managed VPS from an EU provider. The provider, region and size are set in [ADR 0014](0014-provisional-vps-ovhcloud.md). Backups go to storage operated by a different provider ([founding plan: Backups and recovery](../plans/main.md#backups-and-recovery)).

## Consequences

- Cheap, transparent and easy for a successor to understand: everything is on one machine and described in `docs/operations/`.
- The custodian owns OS patching, firewalling, TLS, monitoring and restore drills. These become recurring duties in the runbook (#33).
- The machine is a single point of failure. Availability is traded for simplicity, and recovery time depends on tested backups (#31).
- The stack must run comfortably on a small VPS with modest memory (input to the stack RFP, #6).
