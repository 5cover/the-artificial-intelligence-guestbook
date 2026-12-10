# Project status

Status: Living record (last updated 2026-12-10)

## Current position

The project has an accepted constitution, architecture and product specifications, plus a generated but not yet reproducibly runnable Django prototype in `app/`. The prototype is an interpretation to audit, not the authority for product behavior. It is neither discarded nor accepted wholesale.

Step 1 is complete for the currently identified product decisions. The current phase is **step 2: audit the specifications independently of the prototype**. Documentation governance and consistency corrections identified in that audit are underway. This does not mean the specifications have passed the audit or that the legal drafts are complete.

The prototype was started before all product and architecture decisions had been closed. Work is now proceeding in this order:

1. Make outstanding product and architecture decisions explicit and resolve them.
2. Audit the soundness of the specifications, including security, privacy, consistency and contradictions.
3. Make the prototype reproducibly runnable and explain its setup.
4. Audit the prototype against the settled specifications and decide what to retain, change or replace.

Do not begin deployment or visual design as a substitute for these steps. The accepted no-CSS, server-rendered MVP constraint remains the current implementation baseline, not a final visual design.

## Decisions made for the current design pass

- Keep Django and PostgreSQL as the chosen application stack unless the specification audit finds a concrete mismatch ([ADR 0010](decisions/0010-stack-django-postgresql.md)).
- Keep the application replaceable and the canonical archive independent of the operational database ([ADR 0006](decisions/0006-archive-first-replaceable-application.md)).
- Treat PostgreSQL as a persistence adapter for operational workflows, not as the definition of the domain. Keep domain rules independent of ORM and SQL details. Do not build a JSON-file runtime database without a concrete use case; JSON remains the archive interchange format.
- AI-use disclosure is a multi-select list of kinds of use, with no explicit `none` or `undisclosed` choice. No selected uses means no AI use is declared. A separate boolean says whether the selected use applies only to part of the testimony. Details are available only when at least one use is selected.
- AI-generated spans may be identified in the testimony text itself. The data model will not split testimony content into parts solely to locate AI-generated text.
- Context page design is settled ([ADR 0019](decisions/0019-context-pages.md)). Selecting and writing the initial pages (#36) is later editorial work; the prototype can use stubs.
- Reference shelf design is settled ([ADR 0020](decisions/0020-reference-shelf.md)). Records follow concrete reader needs (#37); example links suffice for the prototype.
- The optional activity domain vocabulary and form guidance are settled ([data model](specs/data-model.md#activity-domains), #27).
- AI use is an optional self-description, distinguishing past experimentation from rare ongoing use without numeric thresholds ([Revision](specs/data-model/Revision.md)).
- Decree 2021-1362 applies for design; the one-year account-email rule is superseded. The remaining pre-launch work is mapping actual collected fields to the statutory categories ([ADR 0021](decisions/0021-hosting-identification-data-retention.md)).
- The erase-on-restore journal lives with the backup provider, not in Git or a database table. Closed illegal-content case files have no routine retention ([ADR 0022](decisions/0022-restore-journal-and-closed-case-deletion.md)).
- Public testimony IDs are sequential from publication and matched exactly. Authors use an ID-free account route; staff review uses an authorized keyed handle ([ADR 0023](decisions/0023-sequential-public-testimony-identifiers.md)).
- The under-16 publication restrictions include organization type and its accompanying note ([ADR 0013](decisions/0013-legal-bases-and-minors.md), D5).
- State-dependent field presence is defined by matrices. The testimony matrix resolves the tombstone conflicts: withdrawal clears publication time as well as language, receipt time and edition period ([data model](specs/data-model/Testimony.md)).
- Ordinary moderation hides unsafe published text in `awaiting-edit`. The testimony's optional [active legal hold reference](specs/data-model/Testimony.md#active-legal-hold-operational) blocks access independently of lifecycle state. Ending a hold writes a `lift-hold` moderation record ([ADR 0024](decisions/0024-lift-hold-decision-and-parental-link-lifetime.md)).
- Parental confirmation links keep the 15-minute magic-link lifetime ([ADR 0024](decisions/0024-lift-hold-decision-and-parental-link-lifetime.md)).
- Moderators sign in with a magic link and TOTP; destructive actions are recorded where they happen, with no separate audit log, and the admin is read-only for domain tables ([ADR 0025](decisions/0025-moderator-totp-and-recorded-destructive-actions.md)).
- Public edits require approval; contributors can hide immediately, manually or until approval. Hidden testimonies are excluded from new editions. PostgreSQL public reads use a filtered view and restricted role implementing the domain eligibility rule ([ADR 0029](decisions/0029-review-edits-and-separate-contributor-hiding.md)).
- Secret-bearing revisions are purged separately from the review decision, including copies and restore replay ([ADR 0028](decisions/0028-purge-secret-bearing-revisions.md)).
- Editions are cumulative. Regular editions cut off on 31 December; rehearsals are unpublished test runs of the builder at a cutoff chosen at build time ([ADR 0026](decisions/0026-cumulative-editions-and-rehearsal-cutoff.md)).
- Two environments, local and production, with invented seed data; production is emptied at launch and the restore drill never modifies it ([ADR 0027](decisions/0027-environments-and-test-data.md)).

## Outstanding decisions

The owner decision queue in [proposals/README.md](proposals/README.md) is currently empty. Record any decisions reopened by the specification audit there.

Setup choices such as type checking, Linux support, Docker Compose, database initialization and developer commands belong to the reproducibility work in step 3 unless the architecture audit shows they affect domain boundaries.

## Outstanding legal deliverables

The [legal drafts](README.md#legal-drafts) are incomplete (#19). Assemble the complete texts and DPIA, then complete the owner's structured self-review under [ADR 0007](decisions/0007-privacy-review-path.md) before public collection (#34). The review path is settled; the work and its outcome remain pending. Prototype consent version placeholders are not approved legal texts.

## Documentation policy

Use this status page to keep the current phase, settled direction and remaining decisions visible. Use chat or the question tool to develop proposals and ask for decisions. Do not add or commit proposal documents unless the owner asks for a durable proposal document. Record accepted architecture and policy decisions in ADRs, retaining the decision and material rationale, not every explored alternative. Update binding specifications when a decision changes them. The repository history preserves prior versions.

## Next action

Replace the remaining prose citations to removed section numbers with checked heading links, then continue the documentation corrections and specification audit without treating prototype behavior as authoritative. Reopen product decisions in the [decision queue](proposals/README.md#decision-queue) when needed. Keep legal drafting and the pre-launch review visible as unfinished deliverables.
