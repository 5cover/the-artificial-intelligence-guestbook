---
name: guestbook-documentation
description: Use for durable documents, specifications, ADRs, legal texts and procedures.
---

# Documentation

## Knowledge lives in the repository

Documentation records the project's current state, binding decisions and specifications, and the knowledge needed to operate and preserve the archive. It is not a transcript of deliberation. Keep durable outcomes in the repository; use version control for history rather than keeping every draft or explored alternative in the live docs.

- Discuss proposals in chat or through the question tool. Do not add or commit proposal documents unless the owner asks for a durable artifact, such as a stabilized RFP.
- List outstanding decisions in the [decision queue](docs/proposals/README.md) with what they block. Keep deferred choices separate, each with a trigger for reopening it; do not list settled implementation work as a decision. Index concluded studies apart from open choices; remove resolved queue items once their outcomes are recorded. Current progress belongs on the Project, not in a second repository status document.
- Record material architecture and policy decisions in ADRs under `docs/decisions/`, stating only the current decision. An ADR carries no status line: every ADR in that directory is accepted, and proposals belong in the decision queue or in chat. Keep rationale and rejected alternatives only when they explain a current choice. Do not record a recommendation as accepted without the owner's decision. When a later decision changes an ADR, rewrite its current text to the new decision and remove the superseded part. When a later decision fully supersedes an ADR, transfer any surviving rule or rationale to the current document, update incoming references, and remove the obsolete ADR. Keep its number unused. Do not narrate amendments, replacements or dates inside an ADR; Git retains that history.
- Update the binding specifications when decisions change required behavior. Record durable research findings in `docs/research/`. Issue threads can hold discussion; put the durable outcome in the appropriate document.

The agent working on the project is the primary custodian of the organization of `docs/`: keep the hierarchy coherent, keep [docs/README.md](docs/README.md) indexed, merge or split documents when that helps a future reader, and fix broken internal links. Moving a document requires updating every link to it.

## Documentation hierarchy

Path|Contents|Authority
-|-|-
`docs/plans/main.md`|Founding plan. Requirements source.|Owner
`docs/constitution/`|Short authoritative principles (Phase A).|Highest. Changes need explicit owner approval.
`docs/decisions/`|Architecture and policy decision records (ADRs), each stating the current decision.|Binding.
`docs/proposals/`|Decision queue and concluded, owner-requested studies such as the stack RFP.|Studies are nonbinding; current ADRs and specifications govern.
`docs/research/`|Findings with sources. Dated.|Informative only.
`docs/specs/`|Specifications: archive format, data model, lifecycle, threat model.|Binding for implementation.
`docs/legal/`|Drafts of privacy notice, register, DPIA, mentions légales, consent texts.|Binding once published.
`docs/operations/`|Service inventory, recurring duties calendar, incident protocols, succession arrangements and procedure results.|Binding for the custodian.
`docs/procedures/`|How to run recurring duties, respond to events and repeat setups. State inputs, ordered steps, outputs and success criteria. State when any external facts were checked.|Binding when run.

Keep the [recurring duties calendar](docs/operations/recurring-duties.md) focused on triggers, cadence and links to procedures. Put the sequence and handoffs in the procedure, and update the calendar when its timing or links change.

Precedence when documents conflict: constitution, then ADRs, then specs, then code. A conflict is resolved by amending the lower document or, with owner approval, the higher one. Never resolve it silently in code.

Directories that do not exist yet are created when their first document is written.

### Document conventions

- Every document under `docs/` starts with a title. Use a status or readiness marker only where it changes how the document may be used: concluded studies, incomplete public/legal texts and procedures that cannot yet be run safely. ADRs carry none. Directory authority and Git history replace dates of acceptance, ratification and amendment.
- Research documents state their date and sources. Claims without a source are marked as inference.
- ADRs receive increasing four-digit IDs (`NNNN-short-slug.md`) and follow [docs/decisions/template.md](docs/decisions/template.md). Do not renumber survivors to close gaps after an obsolete ADR is removed.
- English is the working language of documentation. Public interface text is French and English.
- Markdown with no hard line wrapping, one paragraph per line. Plain hyphens and straight quotes. No decorative Unicode.

### Markdown

Markdown follows the subset below. `mdlint` checks it locally and in CI ([.github/workflows/markdownlint.yml](.github/workflows/markdownlint.yml)), including offline local links. Its bare-URL rule is disabled because it reports existing inline link destinations as bare URLs; numbered section headings are not automatically checked. Both conventions still apply in review.

- ATX headings (`#`), one top-level heading, first line a heading, no heading levels skipped; descriptive headings without manual section numbers, except numbered ADR titles;
- `-` bullets indented by two spaces; ordered lists numbered `1.`, `2.`, `3.` from 1 in every list. Link to descriptive headings instead of citing section numbers in prose;
- fenced code blocks with backticks and a language (`text` when nothing else applies);
- `*emphasis*` and `**strong**` with asterisks;
- inline links `[text](target)` or autolinks `<https://...>` only; no reference-style links, no bare URLs;
- tables without leading and trailing pipes, in the form the mdlint configuration enforces;
- no inline HTML, no trailing whitespace, no two-space line breaks, no line length limit.
- For open questions, use numbered task lists, so they can be referenced unambiguously later. Remove the Open Questions section once every question is resolved.

Diagrams are written in Mermaid (fenced as `mermaid`), never as text art. Use the diagram type that fits the content, for example `stateDiagram-v2` for states and transitions, `sequenceDiagram` for exchanges, `flowchart` only for flows and architectures; do not reduce everything to a generic flowchart.

JSON schema files are formatted with `uv run --locked jsonvet fmt archive/schema`; append `--check` to check without writing.

Run `uv run --locked mdlint check .` before committing documentation. It checks Markdown style and local link destinations, including heading fragments, without fetching external URLs. `uv run --locked mdlint check --fix .` applies mechanical style fixes. Review what the fixes change: renumbering a list or removing a line break can change meaning. Source tags such as `[S12]` are plain text, so write two of them as `[S1] [S2]`, never `[S1][S2]`, which Markdown reads as a reference link.
