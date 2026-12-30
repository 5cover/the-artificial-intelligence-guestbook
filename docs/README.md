# Documentation

Index of the project's documentation. Maintenance conventions and authority precedence are in [AGENTS.md](../AGENTS.md).

See the [README's specifications and progress guidance](../README.md#specifications-and-progress) and the [public GitHub Project](https://github.com/users/5cover/projects/23) for current work.

See the [delivery roadmap](roadmap.md) for the first-release boundary and deferred work.

See the [implementation architecture](ARCHITECTURE.md) for the proposed rebuild and the first publication proof.

## Plan

- [Founding plan](plans/main.md): what the MVP must accomplish and under which constraints.

## Constitution

The authoritative principles are indexed in the [constitution](constitution/README.md).

## Decisions

- [Template](decisions/template.md)
- [0001. Record decisions in the repository](decisions/0001-record-decisions.md)
- [0002. Host on a single self-managed EU VPS](decisions/0002-single-eu-vps.md)
- [0003. Authenticate contributors with email magic links, defended in depth](decisions/0003-email-magic-link-auth.md)
- [0004. The operator is publicly named](decisions/0004-operator-identity.md)
- [0005. Track work publicly](decisions/0005-public-tracking.md)
- [0006. The archive is the primary deliverable; the application is replaceable](decisions/0006-archive-first-replaceable-application.md)
- [0007. Privacy review path for the MVP](decisions/0007-privacy-review-path.md)
- [0008. Canonical domain: theaiguestbook.org, no defensive registrations](decisions/0008-canonical-domain.md)
- [0009. Testimonies are licensed CC BY 4.0, separately from the project's own intellectual property](decisions/0009-testimony-licensing.md)
- [0010. Application stack: Django 5.2 LTS on PostgreSQL 18](decisions/0010-stack-django-postgresql.md)
- [0011. The interface calls a contribution a "testimony" ("témoignage")](decisions/0011-testimony-in-the-interface.md)
- [0012. Project mailbox: `contact@theaiguestbook.org` on OVHcloud's free hosting](decisions/0012-project-mailbox.md)
- [0013. Legal bases, identification-data retention and minors](decisions/0013-legal-bases-and-minors.md)
- [0014. Provisional VPS: OVHcloud VPS-1](decisions/0014-provisional-vps-ovhcloud.md)
- [0015. Backups at Hetzner Object Storage, transactional email through Scaleway TEM](decisions/0015-backups-and-transactional-email.md)
- [0016. Licences for the project's own material and for editions](decisions/0016-project-licensing.md)
- [0017. Development environment and unstyled prototype baseline](decisions/0017-development-environment-and-unstyled-mvp.md)
- [0019. Context pages orient readers without becoming a knowledge archive](decisions/0019-context-pages.md) (#36)
- [0020. Build the reference shelf from reader needs](decisions/0020-reference-shelf.md) (#37)
- [0021. Retain identification data required of hosting services](decisions/0021-hosting-identification-data-retention.md) (#12, #18, #19)
- [0022. Keep the erasure journal off-server and delete closed illegal-content files](decisions/0022-restore-journal-and-closed-case-deletion.md) (#16, #18, #33, #41)
- [0023. Assign sequential public testimony IDs at first publication](decisions/0023-sequential-public-testimony-identifiers.md) (#15, #24)
- [0024. Record the end of a legal hold](decisions/0024-lift-hold-decision-and-parental-link-lifetime.md) (#24, #41)
- [0025. TOTP for moderators, and destructive actions recorded where they happen](decisions/0025-moderator-totp-and-recorded-destructive-actions.md) (#20, #34)
- [0026. Cumulative editions, and a cutoff chosen for each rehearsal](decisions/0026-cumulative-editions-and-rehearsal-cutoff.md) (#38)
- [0027. Two environments, invented test data, and an empty production at launch](decisions/0027-environments-and-test-data.md) (#47)
- [0028. Purge secret-bearing revisions separately from the review decision](decisions/0028-purge-secret-bearing-revisions.md) (#24)
- [0029. Review edits and separate contributor hiding](decisions/0029-review-edits-and-separate-contributor-hiding.md) (#24)
- [0030. Combine public filters and reduce identification risk before publication](decisions/0030-combine-public-filters.md) (#27)
- [0031. Launch without a public moderation turnaround target](decisions/0031-no-public-moderation-turnaround-target.md) (#19, #33)
- [0032. Keep the first release small and defer testimony translations](decisions/0032-simplify-first-release-and-defer-translations.md)
- [0033. Freeze approved content for editions and separate privacy corrections](decisions/0033-freeze-editions-and-separate-privacy-corrections.md)
- [0034. Use a private back office with case-based action history](decisions/0034-private-back-office-and-action-history.md)
- [0035. Keep unsubmitted drafts in the contributor's browser only](decisions/0035-browser-only-drafts.md)
- [0036. Create accounts at the first successful sign-in](decisions/0036-create-accounts-at-first-sign-in.md)
- [0037. Retain only already collected identification data in the first release](decisions/0037-first-release-identification-records.md)
- [0038. Defer the irreversible effects of moderation decisions](decisions/0038-defer-irreversible-moderation-effects.md)
- [0039. Stage back-office decisions and apply them as separate operations](decisions/0039-staged-back-office-work.md)
- [0040. Moderators sign in without email](decisions/0040-moderator-sign-in-without-email.md)
- [0041. Review unfamiliar languages with local machine translation](decisions/0041-review-unfamiliar-languages-locally.md)
- [0042. Confirm parental authorization in parallel with moderation](decisions/0042-parallel-parental-confirmation.md)
- [0043. Keep transactional messages reviewable in French and English](decisions/0043-reviewable-bilingual-messages.md)
- [0044. No shared cache, and per-request edition downloads](decisions/0044-no-shared-cache-and-per-request-downloads.md)
- [0045. At-least-once delivery of transactional mail](decisions/0045-at-least-once-transactional-mail.md)
- [0046. The lifecycle is a pure core behind the persistence adapter](decisions/0046-pure-lifecycle-core.md)

## Proposals

The [decision queue and concluded studies](proposals/README.md) are indexed separately. Concluded studies remain readable evidence, not current rules.

## Reviews

- [Database integrity from typed records](../findings/DATABASE_INTEGRITY_DESIGN.md): incremental persistence design, revision selection and lifecycle probes; not binding decisions.
- [Prototype review notes](../findings/REVIEW_NOTES.md): answers to the owner's source-reading questions and recommendations, not binding decisions.

## Research

- [Stack framework experiments](research/2026-12-28-stack-framework-experiments.md): Ash, Apache Causeway, Django and TypeScript workflow evidence and limits.
- [Custodial indie projects](research/custodial-indie-projects.md): how projects run by individuals handle continuity, abuse and GDPR, and what failed.
- [Legal landscape](research/legal-landscape.md): GDPR, LCEN, DSA and copyright as they apply to the Guestbook. Research, not legal advice.
- [Domain and persistence](research/domain-and-persistence.md): domain choice, registrars, succession, persistent identifiers and edition packaging.
- [Archive failures](research/archive-failures.md): how archives and testimony collections failed (MySpace, Belfast Project, Domesday, Yahoo Groups and others), and requirements for editions.
- [Privacy failures](research/privacy-failures.md): re-identification, stylometry, timing leaks, erasure and minors' data cases, and requirements for the data model, deletion, retention, minors and filters.
- [Moderation failures](research/moderation-failures.md): how moderation breaks on small platforms, and the French and EU duties for illegal content.
- [Institutional custodians](research/institutional-custodians.md): who could receive deposits of the editions or succeed as custodian, and how GDPR withdrawal interacts with each (#42).
- [Interpretability dependencies](research/interpretability-dependencies.md): living diagnostic of the standards and conventions a future reader needs to interpret an edition, with cheap mitigations.
- [Test tools for protocols](research/2026-12-30-test-tools-for-protocols.md): property-based, stateful and import-boundary testing tools, with what is idiomatic here.

## Specifications

- [Identifiers and permanent URLs](specs/identifiers.md) (#15)
- [Threat model](specs/threat-model.md) (#20)
- [Data model and testimony lifecycle](specs/data-model.md) (#14)
- [Withdrawal and deletion lifecycle](specs/deletion-lifecycle.md) (#16)
- [Archive format and edition packaging](specs/archive-format.md) (#13), with its JSON Schemas in [archive/schema/](../archive/schema/)
- [Retention schedule](specs/retention.md) (#18)
- [Browsing, search and filters](specs/browsing-and-filters.md) (#27)
- [Reports](specs/reports.md): how reports of published testimonies are received, prioritized, limited and decided, and how impersonation is handled.
- [Environments and test data](specs/environments-and-test-data.md) (#47)
- [Private back office](specs/back-office.md): queues, named actions, privacy work and action history.
- [Live website design](specs/website-design.md): reading presentation, themes, controls, typography and live-site font delivery.
- [Invariant registry](specs/invariants.md): stable IDs for cross-component invariants, checked by `scripts/check_invariants.py`.
- [Concurrency](specs/concurrency.md): locks, isolation levels and the resolution of conflicting concurrent operations.

## Operations

- [Domain](operations/domain.md): non-secret record of the domain's registration and configuration.
- [Local development](operations/local-development.md): shared database setup, configuration, tests and run commands.
- [Windows setup without administrator rights](operations/local-development-windows.md): install and start the tools on the custodian's Windows machine.
- [Illegal content, threats and third-party notices](operations/illegal-content.md): draft custodian protocol (#41).
- [Recurring duties](operations/recurring-duties.md): when to run each custodial procedure, from daily checks to yearly drills (#33).

## Legal drafts

The review path is settled by [ADR 0007](decisions/0007-privacy-review-path.md): owner self-review, a DPIA using the CNIL PIA tool, and targeted consultation if needed. Drafting (#19) and passing that review (#34) remain required before public collection. The [pre-launch review procedure](procedures/pre-launch-privacy-and-security-review.md) lists the questions to answer and the evidence to collect.

- [Privacy notice](legal/privacy-notice.md) and [processing register](legal/processing-register.md): draft identification-data retention sections (#19).
- [Publishing rules](legal/publishing-rules.md): the closed list of moderation grounds with stable codes, review and reporting (#19).

The full privacy notice and processing register still need completing. The terms and licence grant, publication and parental consent texts, submission warnings, mentions legales and DPIA are not yet assembled as reviewable documents in `docs/legal/`. Prototype wording remains in [the consent form](../app/testimonies/forms.py), [submission page](../app/testimonies/templates/testimonies/submit.html) and [parental confirmation page](../app/testimonies/templates/testimonies/parental_confirm.html); it is material to reconcile with the settled specifications, not approved copy.

## Procedures

See the [procedures index](procedures/README.md) for recurring workflows and repeatable setups, with inputs, steps, outputs and success criteria.

## Planned

- `operations/`: deployment-specific recovery runbook and succession arrangements (#33), still unfinished.
