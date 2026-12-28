# Stack RFP: choosing the application framework for The Artificial Intelligence Guestbook

Status: Nonbinding review. [ADR 0010](../decisions/0010-stack-django-postgresql.md) remains the accepted stack decision.

Research date: 2026-12-28

Issues: #6 (stack RFP) and #7 (application stack decision)

Related: [plan](../plans/main.md), [ADR 0002](../decisions/0002-single-eu-vps.md), [ADR 0003](../decisions/0003-email-magic-link-auth.md), [ADR 0006](../decisions/0006-archive-first-replaceable-application.md), [ADR 0007](../decisions/0007-privacy-review-path.md)

## Current evaluation framework

{read: ../decisions/0010-stack-django-postgresql.md; ../../findings/SYSTEM_DESIGN_ASSESSMENT.md} The specifications and prototype analysis make the workflows and failure boundaries more concrete. A stack change remains a live option because the application is a prototype. This study does not change the accepted Django 5.2 LTS and PostgreSQL 18 decision or the owner's earlier rejection of a numeric security floor. Scores are judgements, not measurements; older research is available in Git history.

{read: ../specs/data-model.md; ../specs/archive-format.md; ../specs/deletion-lifecycle.md; ../decisions/0039-staged-back-office-work.md; ../decisions/0042-parallel-parental-confirmation.md} The domain model, field classifications, lifecycle transitions, public-read boundary and archive contract are existing specifications, not properties that a framework may redefine. They include open questions identified in the [decision queue](README.md#decision-queue) and the [system design assessment](../../findings/SYSTEM_DESIGN_ASSESSMENT.md#specification-issues-requiring-resolution-or-refinement). Assess a complete proposed deployment, including database, jobs, files, hosting and operational procedures, not the framework name in isolation. An unresolved requirement is **unknown**, not a pass; document assumptions and what would change if they are rejected.

### Requirements to demonstrate

{inferred: existing specifications and assessment above (read)} These are demonstration targets for a stack comparison, not a new set of accepted pass/fail gates or a promise that a library supplies the guarantee. Some require an implementation experiment or operational rehearsal, not a feature checklist.

| Property | Evidence to seek | Failure scenario |
| --- | --- | --- |
| Understandable, interface-independent workflows | Locate a consequential operation, its inputs, authorization, transition, transaction boundary, external effects and outcomes from one entry point. Show it can be called from a web request and, where appropriate, a command or job without duplicating policy. | A moderation or withdrawal rule exists only in a view or is bypassed by a direct admin edit. |
| Explicit domain states and contracts | Represent specified identities, states, independent restrictions, transitions and permitted field combinations with understandable types and runtime validation. Check new code with a reproducible project-owned strict type-check command. | A new state or missing case is not surfaced to the maintainer; an invalid external input or stored row is assumed safe because a static type exists. |
| Concurrency and persistence | Demonstrate transaction isolation, locking or equivalent conditional updates, database constraints and migrations against the actual database. Distinguish row-local checks from cross-object policy. | A stale parent confirmation authorizes a newer candidate, or simultaneous approval and confirmation lose the final publication. |
| Public and private boundaries | Show public eligibility and field selection, test a restricted database role against the real public view, and validate actual HTML, search and exported records. Address cached and previously generated artifacts separately. | A pending revision or private account field appears in public output, or clearing one restriction clears an unrelated legal hold. |
| Withdrawal and recovery across resources | Show an authorized operation's durable phases, access blocking, independent replay information, retries and visible incomplete work. Restore an older backup and reconcile before reopening. The exact authority of a prepared instruction remains an owner decision. | A crash after a journal write but before the database commit produces an unsafe replay or silently executes an action reported as failed; a restored backup republishes withdrawn content. |
| Archive freeze, release and correction | Build and validate a package from a consistent eligible snapshot; read its canonical records independently of the application and demonstrate that the actual serving boundary respects later restrictions. Derive a privacy correction from the frozen predecessor, not unrelated current edits. | A withdrawal races the final release check, or a correction incorporates unrelated changes made after the original edition. |
| Operable by one custodian and successor | Trace deployment, updates, failures, retries, backup restoration, monitoring and the dependencies required to reproduce each procedure. Compare cognitive and operational cost, including handwritten integrations and retained data. | A job fails after committing state, or an operator cannot tell whether email was delivered and what follow-up remains. |
| Accessible, multilingual public service | Demonstrate the required contribution and reading flows without client-side JavaScript, accessible server-rendered forms and French and English interface and email localization. | A required contribution step needs JavaScript, or a validation error cannot be understood in the selected interface language. |

{inferred: ../specs/data-model.md and ../specs/archive-format.md (read)} The operational model and public archive have different purposes and access rules. Evaluate explicit, tested mappings between them rather than assuming that a single generated schema can correctly represent requests, private states and public archival records. Static typing, schema validation and database constraints are complementary: none alone proves authorization, correct lifecycle transitions, safe external effects or absence of data leaks. The classification study requested in the [reading notes](../../findings/REVIEW_NOTES.md) is not complete, so do not adopt a replacement field ontology as an evaluation premise.

### How to compare candidates

{inferred: current evaluation targets and project specifications (read)} Compare plausible complete stacks against the same small set of representative workflows: exact-candidate approval and parental confirmation in both orders; restricted public reads with independent hide and hold; withdrawal with interruption and restore; and a frozen edition with a later restriction. Use synthetic data, real database transactions and independently failing adapters where relevant. Report for each property what the stack provides, what the project must build, evidence and limits, and the burden on one maintainer. A framework admin is useful only insofar as it can invoke authorized operations and support the specified back-office work without bypassing them. A built-in feature, low package count or a generated type is not by itself a demonstrated workflow guarantee.

{inferred: ../decisions/0010-stack-django-postgresql.md (read); ../../findings/SYSTEM_DESIGN_ASSESSMENT.md (read)} Compare selective reuse of the prototype with a clean implementation of the same contracts before treating a rewrite as cheaper. The estimates below are not a completed equal-depth survey. The immediate useful experiment is a bounded typed PostgreSQL workflow slice, extended to a challenger; it does not settle the parent-address or recovery-intent decisions, prove production recovery, or decide the stack.

## Candidate assessment

{inferred: current evaluation framework and sources below (read)} **The scores do not establish a clear winner.** With the provisional assumptions below Django is a narrow numerical leader, but the differences among the leading candidates are smaller than the uncertainty in individual judgements. ASP.NET Core, Symfony and TypeScript approaches merit serious consideration, including a change away from Django. This is a research prioritization, not a proven new winner or a recommendation to retain the prototype as-is.

### Scope and scale

{read: ../decisions/0010-stack-django-postgresql.md; ../../findings/SYSTEM_DESIGN_ASSESSMENT.md} This comparison includes thirteen application-stack candidates. The common comparison assumes a supported self-hosted application, PostgreSQL, a custom staged workbench, restricted public reads, scheduled commands, independent recovery information and a specification-compliant archive; it does not assume these have been implemented. PostgreSQL remains the accepted baseline, not a conclusion that alternatives have been freshly eliminated. The candidate notes below describe illustrative configurations, not verified lockfiles. The minimal TypeScript example combines Fastify and its security plugins, Eta templates, Kysely and the PostgreSQL driver, TypeBox, FormatJS and a WebAuthn library; current versions, support and the complete dependency tree remain to be checked.

{inferred: investigation scope and sources below (read)} The scores are **analyst estimates of relative implementation and maintenance burden**, not measured results, requirement passes or predictions of failure. They use the documentation checks below and earlier dated research where identified. Evidence is not equally deep: dependencies, current support, language familiarity, PostgreSQL integration and maintenance have not been independently refreshed for every candidate. Treat every cell as provisional, particularly security, operating burden and longevity; a total does not fill evidence gaps. A score of 1 means substantial bespoke or poorly fitting work, 3 documented or plausible building blocks with substantial project integration, and 5 especially favorable ergonomics for this criterion, not automatic compliance. A one-point change in a cell can materially change the ordering.

### Proposed criteria

{inferred: current evaluation targets and project specifications (read)} The proposed weights total 100 and are not owner-approved priorities. They are a model of priorities to challenge, not a claim that priorities can be measured precisely.

| Code | Criterion | Weight | Basis and boundary |
| --- | --- | --- | --- |
| T | Domain typing and validation | 18 | Expressive state and identifier types, strict repeatable checking, integration with the persistence and web boundaries, and runtime validation. Counts type ergonomics, not proof of authorization or privacy. |
| W | Workflow coherence | 16 | Effort to implement and test visible operations usable from web and commands, with explicit outcomes and no framework-mandated CRUD bypass. |
| P | Persistence and concurrency | 12 | PostgreSQL integration, migrations, constraints, transactions, locks and restricted-role testing. No points merely for promising the database can do it. |
| R | Recovery and archive release | 12 | Effort to implement independently durable instructions, fail-closed recovery, retries, consistent frozen selection and release control. All remain project-level protocols. |
| S | Security and privacy integration | 12 | Supported security mechanisms, sessions, CSRF, access control, input and template handling, and safe integration. Not a numeric security veto; concrete requirements remain mandatory. |
| H | Accessible multilingual web | 12 | Server-rendered, usable no-JavaScript forms, validation and French/English interface and email localization. |
| O | Operator and successor | 10 | The actual staged workbench and inspection, jobs, deployment, observability and restore on one VPS. An admin earns credit only for the work it saves. |
| L | Longevity and governance | 8 | Maintained releases, upgrade path, dependencies and successor ecosystem; avoid counting support windows again under operations. |

### Provisional matrix

{inferred: candidate documentation and source checks below (read)} Each score is 1 to 5; total is the sum of each score times its weight divided by 5. The displayed decimal is arithmetic, not precision. `?` marks a total supported mainly by older or incomplete candidate-specific evidence; it does not mean other rows are verified end to end. In the actual deployment, erasure, public access, archive correctness and other mandatory requirements are **unknown** for every candidate until demonstrated.

| Candidate | T | W | P | R | S | H | O | L | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Django / PostgreSQL | 3 | 4 | 4 | 3 | 4 | 5 | 4 | 5 | 78.0 |
| ASP.NET Core / PostgreSQL | 4 | 4 | 4 | 3 | 4 | 4 | 4 | 4 | 77.6 |
| Symfony / PostgreSQL | 3 | 4 | 4 | 3 | 4 | 5 | 4 | 4 | 76.4 |
| AdonisJS / PostgreSQL | 5 | 4 | 4 | 3 | 3 | 4 | 3 | 2 | 73.6? |
| Minimal TypeScript / Fastify / PostgreSQL | 5 | 4 | 4 | 3 | 3 | 3 | 3 | 3 | 72.8 |
| Laravel / PostgreSQL | 3 | 4 | 4 | 3 | 4 | 4 | 4 | 3 | 72.4? |
| SvelteKit / PostgreSQL | 5 | 3 | 4 | 3 | 3 | 4 | 3 | 3 | 72.0? |
| Rails / PostgreSQL | 2 | 4 | 4 | 3 | 4 | 4 | 4 | 3 | 68.8? |
| Phoenix / PostgreSQL | 2 | 4 | 4 | 3 | 4 | 4 | 4 | 3 | 68.8? |
| Next.js self-hosted / PostgreSQL | 5 | 3 | 4 | 3 | 3 | 3 | 2 | 3 | 67.6? |
| Go / PostgreSQL | 3 | 3 | 4 | 3 | 3 | 3 | 4 | 4 | 66.0? |
| Bare Node.js, no-dependency proposal | 3 | 2 | 2 | 2 | 1 | 1 | 4 | 4 | 46.0? |
| WordPress, CMS proposal | 1 | 2 | 2 | 2 | 2 | 3 | 3 | 3 | 42.4? |

{inferred: source checks and assumptions above (read)} These numbers deliberately give common `R=3` to plausible PostgreSQL application stacks: none has demonstrated the Guestbook's cross-resource protocol. `P=4` for those rows assumes a suitable maintained PostgreSQL adapter, migrations and role configuration, not that they have been tested. The bare-runtime and CMS proposals instead require an unverified persistence and workflow assembly; their lower scores are estimates, not evidence that implementing the requirements is impossible. The no-dependency Node proposal must also implement security, validation and localization itself, so low `S` and `H` express work and risk, not the quality of Node's runtime. WordPress's CMS model is a poor assumed fit for the custom lifecycle and database boundary, not a general assessment of WordPress security.

{inferred: candidate documentation and project specifications (read)} Row-specific reasoning and uncertainties:

- **Django:** Its server forms, localization and inspection tools support `H=5` and `O=4`; model-centric admin is not the workbench. Strict Python domain code is possible, but the dynamic ORM and independent stubs lower `T` relative to the TypeScript candidates. The existing 1,207-diagnostic baseline measures this prototype, not Python's inherent defect rate or a rewrite estimate.
- **ASP.NET Core:** `T=4` credits statically checked C# and `P=4` assumes an appropriate PostgreSQL provider; the actual domain model, provider integration, workbench and owner learning cost remain untested. `H=4` credits server-side web tooling without claiming the project has accessible forms or complete translations.
- **Symfony and Laravel:** PHP language types and additional static analysis justify provisional `T=3`, not an assumption that all ORM paths are checked. Server-side forms and localization favor Symfony; Laravel's job and web tooling support the estimates, while upgrade and checker costs require fresh comparison.
- **Minimal TypeScript:** `T=5` credits discriminated unions and strict checking; separate runtime validators, safe SSR, sessions, CSRF, localized forms, jobs and the workbench must still be assembled and maintained. `S=3`, `H=3` and `O=3` reflect that integration, not a claim its libraries are inherently unsafe. The exact complete dependency set and its maintenance are not refreshed.
- **AdonisJS:** TypeScript-first server development and integrated framework components motivate `T=5`, `W=4` and `H=4`. `L=2` is a cautious, low-confidence estimate pending an updated support and maintainer survey, not a verified impending abandonment. It deserves investigation before it is excluded.
- **SvelteKit and Next.js:** `T=5` reflects TypeScript, not complete typed persistence or templates. `W=3` and `O=3` or `2` assume more project-specific backend and operator assembly; this must be measured. SvelteKit explicitly documents no-JavaScript forms. Next.js's actual self-hosted caching and invalidation need particular testing before sensitive content is served.
- **Rails and Phoenix:** The estimates credit cohesive server frameworks and PostgreSQL integration but give `T=2` for the expected static-checking friction, not absence of runtime validation. Phoenix supports conventional non-LiveView authentication generation; Rails has database-backed jobs, with transaction behavior depending on queue configuration. Reassess both if domain-model checking or the operator's familiarity proves better than assumed.
- **Go:** `T=3` credits compiled types but not exhaustiveness for all modeled states; `O=4` assumes a simple deployment but includes no measured cost for a complete forms, localization, auth and operator assembly. A small binary alone does not establish a small maintenance burden.
- **Bare Node.js and WordPress:** These retain useful edge cases, not realistic finalists without a complete revised assembly. The assumptions above do not establish current package or plugin status.

### Sensitivity and decision

{inferred: provisional matrix above (inferred); weighted arithmetic} Moving six weight points from operator/successor to typing changes Django from 78.0 to 76.8, ASP.NET Core remains 77.6, AdonisJS rises from 73.6 to 76.0 and minimal TypeScript from 72.8 to 75.2. Moving six points in the opposite direction changes Django to 79.2, ASP.NET Core to 77.6, AdonisJS to 71.2 and minimal TypeScript to 70.4. These examples test priorities, not whether the assumed scores are correct. A one-point change to Django's `L` changes its total by 1.6 points; a one-point change to TypeScript's `H` changes its total by 2.4 points. The apparent lead is therefore not robust evidence for a stack choice.

{inferred: matrix, owner statement and assessment (read)} **Working recommendation:** retain PostgreSQL as the common comparison baseline; compare Django against at least one complete TypeScript option in a small, time-bounded implementation, with ASP.NET Core and Symfony as credible alternatives rather than eliminated candidates. Include AdonisJS in the TypeScript selection because it may trade assembly work for framework convention; choose between it and the minimal assembly only after checking current support and the required components. A useful first comparison implements candidate-specific approval and confirmation in both orders, concurrent PostgreSQL operations, a restricted public role and an operator action callable without HTTP. Include strict type checking, tests, setup instructions and a maintainer walkthrough. Then separately prototype failure boundaries for withdrawal and release; the first slice does not establish their safety. Record lines of responsibility, dependencies, unfamiliar concepts, failed cases and effort, not just file or line counts. A TypeScript rewrite may be preferable; neither its cost nor Django's adaptation cost has been measured.

{read: ../specs/data-model.md; ../specs/deletion-lifecycle.md; ../specs/archive-format.md; README.md#decision-queue} Before selecting a stack, resolve or explicitly bound parent-address retention and the authority of uncommitted recovery instructions, and complete the field-classification investigation. The experiment may use synthetic assumptions without deciding those policies. The owner's comfort with TypeScript is known; their current PHP, C#, Go and other experience and preference are not established by this study. A final choice, including whether to amend ADR 0010, belongs to the owner.

### Sources

{read: linked documents fetched 2026-12-28} These checks establish the stated features or support policies, not complete implementations or comparable end-to-end trials:

- [Django admin](https://docs.djangoproject.com/en/5.2/ref/contrib/admin/) describes a model-centric internal management tool and recommends custom views for process-centric interfaces. [Django querysets](https://docs.djangoproject.com/en/5.2/ref/models/querysets/) document row locking and the transaction-testing caveat. [django-stubs](https://github.com/typeddjango/django-stubs) is independent of Django and describes its mypy plugin and compatibility.
- [Symfony 7.4 support](https://symfony.com/releases/7.4) lists security fixes through November 2029. [Microsoft's .NET support policy](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core) includes ASP.NET Core and Entity Framework Core; candidate-specific PostgreSQL integration remains untested here.
- [TypeScript narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing) describes discriminated unions and exhaustive checking. [Node's native TypeScript guide](https://nodejs.org/learn/typescript/run-natively) distinguishes type stripping from type checking. [Fastify type providers](https://fastify.dev/docs/latest/Reference/Type-Providers/) describe schema-based inference, not privacy-safe archive mapping.
- [AdonisJS introduction](https://docs.adonisjs.com/introduction) and its [validation guide](https://docs.adonisjs.com/guides/basics/validation) describe a TypeScript-first server framework and reusable validators. Current support and security lifecycle and the complete deployment remain to be checked.
- [SvelteKit form actions](https://svelte.dev/docs/kit/form-actions) work without client-side JavaScript; [Phoenix's authentication generator](https://phoenix.hexdocs.pm/Mix.Tasks.Phx.Gen.Auth.html) offers conventional controllers as well as LiveView; [Rails Active Job](https://guides.rubyonrails.org/active_job_basics.html) describes its database-backed queue and transaction considerations. These do not prove the Guestbook's full flows.
- [SQLAlchemy's typing documentation](https://docs.sqlalchemy.org/en/20/orm/extensions/mypy.html) describes modern typed mappings without the older mypy plugin. A Python web stack using that adapter is an additional plausible option not scored here; whether it improves this project enough to justify a different web and admin assembly remains untested.

{read: candidate research performed 2026-11-15; see Git history} Earlier research consulted [Laravel's release policy](https://laravel.com/docs/releases), [localization](https://laravel.com/docs/13.x/localization) and [queues](https://laravel.com/docs/13.x/queues); [Rails maintenance](https://rubyonrails.org/maintenance); [Go's security policy](https://go.dev/security/policy); [AdonisJS internationalization](https://docs.adonisjs.com/guides/digging-deeper/i18n) and [authentication](https://docs.adonisjs.com/guides/auth/introduction); and [Fastify's support policy](https://fastify.dev/docs/latest/Reference/LTS/). These links support investigation of the candidate assemblies, not the current health of every dependency or an end-to-end guarantee. Search-only findings about WordPress and Next.js were not independently refreshed.

## Architecture sketch (applies to any winner)

{read: ../decisions/0010-stack-django-postgresql.md; ../decisions/0006-archive-first-replaceable-application.md} The accepted baseline is a reverse proxy, one Django application, PostgreSQL, systemd timers for jobs, encrypted off-site backups and an archive exporter through the domain layer. The canonical archive format is independent of the application. This baseline does not settle the outcome of this stack review or remove the current specifications' public-read, withdrawal, restore and release requirements. The proposed comparison assumes the same broad deployment constraints for each candidate, not identical implementations.

{read: ../specs/data-model.md; ../specs/deletion-lifecycle.md; ../specs/archive-format.md} In particular, restricted public reads do not revoke already generated artifacts; backup restoration must account for independent recovery information; and edition selection, validation and release have separate boundaries. The [system design assessment](../../findings/SYSTEM_DESIGN_ASSESSMENT.md) explains the outstanding protocol questions and tests.
