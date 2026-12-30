# AGENTS.md

Project-local instructions for The Artificial Intelligence Guestbook.

## Project and authority

A public archive of first-person testimonies about living through the AI era: "A human time capsule of the AI era."

The archive is the primary deliverable, not the website. The web application is an operational front end that must remain replaceable ([ADR 0006](docs/decisions/0006-archive-first-replaceable-application.md)).

Operator and publisher: Raphaël Bardini, a private individual in France. GDPR applies to everything.

A1 Precedence is constitution, ADRs, specifications, then code. Constitution changes require explicit owner approval. Resolve conflicts by amending the lower document or obtaining approval for the higher one, never silently in code.

### Binding documents

A2 The following documents govern project work. Paths name entire directories unless a file is specified:

- [Founding plan](docs/plans/main.md): owner-authored requirements source.
- [Constitution](docs/constitution/): highest-authority principles; changes require explicit owner approval.
- [Architecture and policy decision records](docs/decisions/): accepted, binding decisions. The template is a writing aid, not an accepted decision.
- [Specifications](docs/specs/): binding requirements for implementation.
- [Legal texts](docs/legal/): binding once published; unpublished drafts are not binding legal texts.
- [Operations documentation](docs/operations/): binding for the custodian.
- [Procedures](docs/procedures/): binding when run.

A3 Studies and proposals in `docs/proposals/`, research in `docs/research/`, and assessments in `findings/` are nonbinding. Recommendations in them do not authorize changes to the binding documents above.

Before adding a feature, ask: does it make it easier to preserve, understand, discover or responsibly maintain human testimony? The scarce resource is custodial attention.

## Task routing

T1 Load only applicable skills from the table. Combine them for cross-cutting work. Open the linked file directly if automatic discovery is unavailable.

Task|Skill
-|-
Assessment|[Assessment](.agents/skills/guestbook-assessment/SKILL.md)
Implementation|[Implementation](.agents/skills/guestbook-implementation/SKILL.md)
Documentation|[Documentation](.agents/skills/guestbook-documentation/SKILL.md)
Tracking|[Tracking](.agents/skills/guestbook-tracking/SKILL.md)
Research|[Research](.agents/skills/guestbook-research/SKILL.md)

T2 For code-level reviews, also load implementation. For durable reports or research documents, also load documentation. Findings do not authorize fixes or changes to accepted decisions.

## Terminology

The individual contribution is a testimony. Other terms: "contributor", "archival record", "edition" (public: "time capsule"), "context", "reference shelf".

Public interface copy stays plain: "sign the guestbook", "leave a testimony", "read the guestbook", "time capsule".

Dated research documents in `docs/research/` keep the wording of their date and are not rewritten for terminology. Data model names should be consistent with `docs/specs/`.

## Working files

Use project directory ignore/ in place of system temp directories for throwaway scripts and spikes, saved command output, and other transient files or bespoke one-time work. Everything in it is gitignored. Create the directory if it doesn't exist. Keep the files organized into task-based subdirectories to avoid conflicts. Do not remove anything you haven't created. Rationale: observable behavior and robustness.

## Commits

- Conventional Commits (`docs:`, `feat:`, `fix:`, `chore:`...) with descriptive bodies. Reference issues (`Refs #2`, `Closes #2`).
- Commit on the current branch. No branching workflow has been defined yet; ask the owner before creating one.
- Plan files in the repository are committed alongside the work they describe.
- Never commit secrets. `.env` is ignored and must stay ignored.
- Do not push anything unless explicitly asked.
- Fix a typo, a lint failure or another small mistake in an unpushed commit by amending that commit (`git commit --amend`, or a soft reset and amend when it is not the last one), not with a separate commit. A separate commit is for a change of substance. Pushed commits are never rewritten.

## Maintenance

M1 Keep this file and affected skills current in the same change as the convention change. Keep general project rules here and task-specific detail in skills.
