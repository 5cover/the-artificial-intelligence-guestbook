---
name: guestbook-assessment
description: Use for specification audits, prototype reviews and architecture assessments.
---

# Assessment

## Design and delivery workflow

Read the [README's specifications and progress guidance](README.md#specifications-and-progress) and the [public Project](https://github.com/users/5cover/projects/23) for current work before starting. The repository holds binding decisions and specifications; the Project holds progress on substantial executable deliverables. If Project access is unavailable, inspect the linked issues and say that board status could not be verified. Do not infer requirements from issue descriptions when they conflict with the repository.

Use this sequence for the current design pass:

1. Make outstanding product and architecture decisions explicit and close them before moving on. Keep setup, tooling and visual presentation separate from product behavior and architecture.
2. Audit the specifications independently of the prototype for soundness, including security, privacy, gaps and contradictions. Surface any decisions the audit reopens.
3. Make the existing prototype reproducibly runnable and document how to run it.
4. Audit the prototype against the settled specifications and decide what to retain, change or replace.

Treat `app/` as an interpretation to evaluate, not a source of requirements. The earlier prototype handoff is in Git history, not the current work order. Model the domain and archive contracts independently of the database. Keep business rules free of Django ORM and SQL concerns; PostgreSQL is the operational persistence adapter, not the definition of the domain.

## findings/

The findings/ directory preserves the results of investigative and analytical tasks, including audits, reviews, architectural studies, and non-binding assessments that warrant retention in the repository. Its contents are informative, not normative: they do not constitute specifications, accepted architectural decisions, implementation instructions, or authoritative project documentation. Findings may be provisional, outdated, or superseded, and their recommendations must not be treated as approved merely because they are recorded there. Accepted conclusions should be incorporated into the appropriate authoritative project documents.
