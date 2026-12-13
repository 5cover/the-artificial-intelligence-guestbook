# 0005. Track work publicly

Status: Accepted (2026-11-15)

Issue: #1

## Context

The repository is public. The owner first intended a private Kanban board, then chose to make it public.

## Decision

Substantial executable work is tracked in public: issues in this repository, milestones per plan phase (A to G), and a public GitHub Project at <https://github.com/users/5cover/projects/23>. The Project records current progress, while the repository's constitution, ADRs, specifications, decision queue and roadmap define the product and deferred choices. Immediate tasks and specification changes do not need Project cards. Historical specification issues may remain closed as evidence but are archived from the active Project view. The boundary and status workflow are in the [README](../../README.md#specifications-and-progress).

## Consequences

- Transparency suits an archive that asks for public trust.
- Current progress has one home. A completed issue is closed and its Project status is set to Done before archiving; a deferred capability is recorded with its reopening trigger and removed from the active view.
- Nothing sensitive may be written in issues: no contributor data, no unredacted abuse reports, no security vulnerabilities before they are fixed. Security reports need a private channel (a `SECURITY.md` and GitHub private vulnerability reporting) before launch.
