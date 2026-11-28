# Review the project's custody arrangements

Status: Draft (2026-11-28). Based on repository specifications; support dates and provider instructions must be checked when run.

## Inputs

The retention schedule, privacy notice and live systems; the domain account and renewal details; the installed operating system, database and framework releases; the succession envelope and escrow; and the recurring procedures and agent instructions.

## Steps

1. Compare actual data retention against the [retention schedule](../specs/retention.md) and the privacy notice. Fix mismatches.
2. Before the registration anniversary, follow the [domain recurring checks](register-and-configure-domain.md#9-recurring-checks). Check expiry, auto-renewal, payment card, DNSSEC and registrar two-factor authentication.
3. Check support windows for the OS, PostgreSQL, Django and Python. Schedule any necessary upgrade before support ends.
4. Check the succession envelope and escrow, including that codes, keys and instructions are current. Update them where needed.
5. Re-read the [recurring duties calendar](../operations/recurring-duties.md), its linked procedures and [AGENTS.md](../../AGENTS.md). Correct anything that no longer matches practice.

## Outputs and success

Retention discrepancies are fixed, the domain checks are complete, necessary upgrades are scheduled, succession material is current and the operating documentation reflects the actual arrangements.

## Sources

[Continuity](../constitution/continuity.md), [retention schedule](../specs/retention.md), [stack ADR](../decisions/0010-stack-django-postgresql.md), and [domain procedures](register-and-configure-domain.md).
