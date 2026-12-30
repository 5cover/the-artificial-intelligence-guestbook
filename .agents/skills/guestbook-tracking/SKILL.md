---
name: guestbook-tracking
description: Use for work selection, issues and GitHub Project management.
---

# Tracking

## Tracking

- GitHub Project (public): <https://github.com/users/5cover/projects/23>. The boundary and status meanings are in the [README](README.md#specifications-and-progress).
- Issues live in this repository. Milestones map to plan phases A to G. Labels: `decision`, `research`, `legal`, `ops`, `area:*`, plus the GitHub defaults. Historical decision and specification issues remain as records but are archived from the active Project view.
- Create an issue and Project item only for a substantial executable deliverable that spans the current session, needs a handoff, or has an external dependency. Complete small tasks directly. Record specification changes, decisions and deferred possibilities in the appropriate repository documents, not as current-progress cards. An unfinished public/legal text, operational procedure or context page can be a tracked deliverable when it is a separate release gate.
- `Idea` is an unready executable candidate; `Ready` is actionable; `In Progress` means work is actively happening; `Pending` has a named blocker; `Done` is completed; `Nope` means deliberately not doing the issue's work. Do not use `In Progress` for a phase-wide backlog. Link each item to its governing document and state its concrete completion condition without duplicating the specification.
- When starting tracked work, set the item to `In Progress`. When it is complete, close the issue, set `Done` and archive the card. When deferring a capability, record its trigger in the roadmap or decision queue, close the issue as not planned for now, and archive its card. Reopen it only when the trigger occurs. Keep issue and Project state consistent at each transition; do not create an issue merely to record work that is already complete.
- The `gh` CLI is used for project operations. Project node ID: `PVT_kwHOAmiDks4Brvf4`. Status field ID: `PVTSSF_lAHOAmiDks4Brvf4zhqAwAU`.
- Set board statuses with `./scripts/set-project-status.ps1 -Status 'In Progress' -Issue 13, 14` (PowerShell). It retries the transient GitHub API failures that are common here.
