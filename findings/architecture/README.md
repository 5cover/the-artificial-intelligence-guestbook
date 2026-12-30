# Architectural decomposition study

Status: nonbinding analysis requested by the owner on 2026-12-30. It does not amend the constitution, the decisions, the specifications or the code. Its recommendations become binding only when the owner accepts them through the usual channels ([AGENTS.md](../../AGENTS.md)).

## Question

Can the guestbook be split into components that are each implementable, testable and reviewable in isolation, so that a globally coherent system follows from implementing and composing them correctly, instead of requiring every implementation agent to exercise application-wide judgment?

## Short answer

Only partly, and the boundary is informative.

- Splitting by technical layer does not help. Every layer needs the candidate lifecycle, so each layer stays as wide as the whole domain.
- The guestbook has one tall core: the lifecycle of a testimony candidate. Publication, consent gates, hiding, legal holds, moderation decisions and public identifiers must change together in one transaction. Splitting that core across agents or modules duplicates the publication rule and reintroduces the races the specifications forbid. It needs exactly one owner.
- Around that core are narrow components whose contracts are already close to explicit: the archive writer, the Markdown renderer, transactional notifications, the recovery journal, context and reference material, and identity and access. They can be implemented in parallel from contracts and fixtures, without the database and without each other's internals. This is where isolation pays.
- Withdrawal and edition release are tall too. They cross from the database into hosting, the recovery journal, mail, caches, search engines and mirrors, so they cannot be atomic. They need explicit phases that record their current step and fail closed.
- Global coherence then depends on three mechanisms rather than on prompting: one owner for each shared mechanism, a pure domain core that serves as the oracle for the database adapter, and checks that run mechanically (import boundaries, specification conformance, constraint tests, sentinel leak tests).

The study found one specification contradiction about scheduled removal of a published testimony and one overstated statement about uniqueness. The owner's review resolved both. Several items in the earlier findings are already settled and should not be reopened. See [open decisions, specification defects and limits](open-decisions-and-limits.md).

## Files

- [Essential complexity and coupling](essential-complexity.md)
- [Decomposition strategies compared](decomposition-strategies.md)
- [Components, communication and contracts](components-and-contracts.md)
- [Invariant ownership and global complexity](invariants-and-global-complexity.md)
- [Verification and autonomous feasibility](verification-and-feasibility.md)
- [Open decisions, specification defects and limits](open-decisions-and-limits.md)

## Method and sources

The study read the founding plan, the constitution, the README, the data model conventions and object specifications, the deletion lifecycle, the archive format, identifiers, retention, the back office, the threat model, reports, browsing, the decisions these cite, the decision queue, and the earlier analyses in [findings](../) (workflow stages, database integrity, and the system design assessment, which the owner's review then removed). It did not read the prototype under `app/`, as the study brief requires, and did not read `docs/ARCHITECTURE.md` in its first pass. A later comparison with it is recorded in [open decisions](open-decisions-and-limits.md#corrections-to-the-earlier-findings), item C4. No experiment, benchmark or legal analysis was run. Citations point to the current text of the cited files.
