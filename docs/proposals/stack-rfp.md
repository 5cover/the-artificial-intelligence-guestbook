# Stack RFP: choosing the application framework for The Artificial Intelligence Guestbook

Status: Nonbinding study. [ADR 0010](../decisions/0010-stack-django-postgresql.md) remains the accepted stack decision.

Research date: 2026-12-28

## Recommendation

{inferred: existing specifications and candidate evidence below (read); recorded experiments (verified)} Continue with **Django and PostgreSQL**, while redesigning the application's domain and workflow architecture. Django provides established server-rendered forms and localization, and a typed Python domain can be kept independent of its ORM. This recommendation does not imply keeping the prototype unchanged: evaluate its components against the settled contracts separately.

{inferred: candidate documentation and experiment results (read)} **Ash with Phoenix and PostgreSQL is the principal workflow-oriented alternative.** Its named resource actions, policies and callable interfaces suit the desired operation-centered model; choosing it means learning Elixir and tracing Ash's DSL, policies and integrations. Consider TypeScript when strong modeled types and the owner's familiarity outweigh the assembly work, or Causeway when Java and generated internal interfaces are particularly attractive. Causeway's applicable security-support period needs clarification. ASP.NET Core and Symfony remain credible alternatives.

{inferred: scoring matrix and candidate evidence below (read)} ASP.NET Core's 77.6 versus Django's 76.4 is a result of one-point judgments on typing and web tooling, not a demonstrated decisive advantage. C# has compiler-integrated static checking; strict Python type checking is also practical, though Django's dynamic APIs need external stubs and a plugin. No Guestbook-specific C# workflow was tested here. A meaningful advantage in typed workflow integration, or difficulty maintaining Django's domain boundary, could change this recommendation.

{inferred: <https://learn.microsoft.com/en-us/dotnet/fsharp/what-is-fsharp/>; <https://learn.microsoft.com/en-us/dotnet/fsharp/scenarios/web-development>; <https://docs.sqlalchemy.org/en/20/orm/extensions/mypy.html> (read)} Two additional options are not scored: F# on ASP.NET Core offers records, discriminated unions and pattern matching; a Python stack with SQLAlchemy offers another typed persistence approach. Neither has been tested against the Guestbook workflows here. They are alternatives to investigate if language-level modeling or ORM integration becomes decisive, not reasons by themselves to replace the baseline.

{read: ../decisions/0010-stack-django-postgresql.md; ../specs/data-model.md; ../specs/deletion-lifecycle.md; ../specs/archive-format.md} The accepted decision and binding specifications remain authoritative. Open parent-address retention, recovery-instruction authority and field-classification questions must be resolved or bounded for the affected implementation; this study does not establish that they block choosing a stack.

## What the decision must support

{inferred: ../specs/data-model.md; ../specs/archive-format.md; ../specs/deletion-lifecycle.md; ../decisions/0039-staged-back-office-work.md; ../decisions/0042-parallel-parental-confirmation.md (read)} Compare complete self-hosted assemblies against the existing domain model and archive contract, including the database, jobs, files, hosting and procedures. The decisive requirements are:

- **Understandable operations:** consequential transitions, authorization, transactions and outcomes are traceable and callable from the web and, where appropriate, commands or jobs. A view or admin edit must not be a policy bypass.
- **Domain states and validation:** explicit identities, states and permitted combinations, with reproducible strict checking and runtime validation at boundaries.
- **Concurrency and privacy:** PostgreSQL transactions, constraints and restricted public reads prevent stale decisions, lost updates and disclosure of private or ineligible content.
- **Withdrawal and recovery:** durable, truthful progress, independently recoverable instructions, retries and restored-backup reconciliation; a failure to block hosted content must remain visible.
- **Archive:** a consistent eligible snapshot, independent canonical export, release checks and privacy corrections derived from the frozen predecessor.
- **Operability and public access:** one custodian and a successor can operate and restore the service; essential French and English journeys work accessibly without client-side JavaScript.

{inferred: ../specs/data-model.md; ../specs/archive-format.md (read)} No framework supplies these system-level guarantees by its name alone. An application must show that its actual configuration, database access, external effects and operating procedures satisfy them.

## How the candidates compare

{inferred: candidate documentation and recorded experiments (read and verified as marked)} The matrix scores relative implementation and maintenance burden from 1 to 5: 1 denotes substantial bespoke or poorly fitting work, 3 useful building blocks with substantial integration, and 5 especially favorable fit. The proposed weights total 100 and are not owner-approved priorities. Totals are weighted arithmetic, not measured precision or gate passes. Evidence differs in depth between candidates; the focused experiments are described [separately](../research/2026-12-28-stack-framework-experiments.md).

### Criteria

Code|Criterion|Weight|Basis and boundary
-|-|-|-
T|Domain typing and validation|18|Expressive state and identifier types, strict repeatable checking, integration with the persistence and web boundaries, and runtime validation. Counts type ergonomics, not proof of authorization or privacy.
W|Workflow coherence|16|Effort to implement and test visible operations usable from web and commands, with explicit outcomes and no framework-mandated CRUD bypass.
P|Persistence and concurrency|12|PostgreSQL integration, migrations, constraints, transactions, locks and restricted-role testing. No points merely for promising the database can do it.
R|Recovery and archive release|12|Effort to implement independently durable instructions, fail-closed recovery, retries, consistent frozen selection and release control. All remain project-level protocols.
S|Security and privacy integration|12|Supported security mechanisms, sessions, CSRF, access control, input and template handling, and safe integration. Not a numeric security veto; concrete requirements remain mandatory.
H|Accessible multilingual web|12|Server-rendered, usable no-JavaScript forms, validation and French/English interface and email localization.
O|Operator and successor|10|The actual staged workbench and inspection, jobs, deployment, observability and restore on one VPS. An admin earns credit only for the work it saves.
L|Longevity and governance|8|Maintained releases, upgrade path, dependencies and successor ecosystem; avoid counting support windows again under operations.

### Scoring matrix

Candidate|T|W|P|R|S|H|O|L|Total
-|-|-|-|-|-|-|-|-|-
ASP.NET Core / PostgreSQL|4|4|4|3|4|4|4|4|77.6
Django / PostgreSQL|3|4|4|3|4|5|4|4|76.4
Symfony / PostgreSQL|3|4|4|3|4|5|4|4|76.4
AdonisJS / PostgreSQL|5|4|4|3|3|4|3|2|73.6
Minimal TypeScript / Fastify / PostgreSQL|5|4|4|3|3|3|3|3|72.8
Laravel / PostgreSQL|3|4|4|3|4|4|4|3|72.4
SvelteKit / PostgreSQL|5|3|4|3|3|4|3|3|72.0
Apache Causeway / Java / PostgreSQL|4|4|4|3|3|3|4|3|71.2
Rails / PostgreSQL|2|4|4|3|4|4|4|3|68.8
Phoenix / PostgreSQL|2|4|4|3|4|4|4|3|68.8
Ash / Elixir / PostgreSQL|3|4|4|3|3|4|3|3|68.0
Next.js self-hosted / PostgreSQL|5|3|4|3|3|3|2|3|67.6
Go / PostgreSQL|3|3|4|3|3|3|4|4|66.0
Blood / PostgreSQL (pre-alpha)|4|3|3|2|2|2|2|1|51.2
Bare Node.js, no-dependency proposal|3|2|2|2|1|1|4|4|46.0
WordPress, CMS proposal|1|2|2|2|2|3|3|3|42.4

{inferred: candidate evidence and project requirements (read)} The PostgreSQL candidates share `R=3` because the independent recovery and archival protocol is project work across all of them; Blood's lower `R` is explained below. Their `P=4` assumes an appropriate PostgreSQL adapter, migrations and role configuration. The no-dependency Node and WordPress rows are edge cases rather than recommended finalists.

### Why the scores differ

{inferred: candidate documentation and project specifications (read)} The row judgments are:

- **Django:** `H=5` credits the direct fit between its documented server-side forms and localization and the planned public journeys; it is not proof of accessible pages or an exclusive advantage over Symfony or Phoenix. `O=4` credits inspection tools, although the model-centric admin is not the workbench. `L=4` credits its established governance and published support schedule without assuming an extraordinary longevity advantage over other maintained ecosystems. Strict Python domain code is possible, but the dynamic ORM and independent stubs lower `T` relative to the TypeScript candidates. The existing 1,207-diagnostic baseline measures this prototype, not Python's inherent defect rate or a rewrite estimate.
- **ASP.NET Core:** `T=4` credits statically checked C# and `P=4` assumes an appropriate PostgreSQL provider; the actual domain model, provider integration, workbench and owner learning cost remain untested. `H=4` credits server-side web tooling without claiming the project has accessible forms or complete translations.
- **Symfony and Laravel:** PHP language types and additional static analysis justify provisional `T=3`, not an assumption that all ORM paths are checked. Server-side forms and localization favor Symfony; Laravel's job and web tooling support the estimates, while upgrade and checker costs require fresh comparison.
- **Minimal TypeScript:** `T=5` credits discriminated unions and strict checking; this is a low-confidence estimate of overall typing and validation, not a demonstration of the web and persistence integration also included in `T`. Separate runtime validators, safe SSR, sessions, CSRF, localized forms, jobs and the workbench must still be assembled and maintained. `S=3`, `H=3` and `O=3` reflect that integration, not a claim its libraries are inherently unsafe. The exact complete dependency set and its maintenance are not refreshed.
- **AdonisJS:** TypeScript-first server development and integrated framework components motivate `T=5`, `W=4` and `H=4`. `L=2` is a cautious, low-confidence estimate pending an updated support and maintainer survey, not a verified impending abandonment. It deserves investigation before it is excluded.
- **SvelteKit and Next.js:** `T=5` reflects TypeScript, not complete typed persistence or templates. `W=3` and `O=3` or `2` assume more project-specific backend and operator assembly; this must be measured. SvelteKit explicitly documents no-JavaScript forms. Next.js's actual self-hosted caching and invalidation need particular testing before sensitive content is served.
- **Rails and Phoenix:** The estimates credit cohesive server frameworks and PostgreSQL integration but give `T=2` for the expected static-checking friction, not absence of runtime validation. Phoenix supports conventional non-LiveView authentication generation; Rails has database-backed jobs, with transaction behavior depending on queue configuration. Elixir 1.20's gradual compiler checking materially challenges the Phoenix typing estimate; it needs the same practical comparison proposed for Ash below, rather than a silent score change.
- **Ash:** `W=4` credits named resource actions, policies and callable interfaces, which directly support operation-centered design. `T=3` reflects Elixir's gradual checks and runtime action validation rather than comprehensive static enforcement. `P=4` credits AshPostgres and the tested versioned update, conditional on writer discipline. `S=3`, `H=4` and `O=3` account for integrating identity, Phoenix, jobs and an operator workbench; `L=3` reflects separately versioned packages and an unestablished support horizon.
- **Apache Causeway:** `W=4` credits domain actions and headless interactions; `T=4` credits Java types and the tested exhaustive switch expression. `O=4` credits generated interfaces for domain actions. `P=4` assumes a JPA/PostgreSQL assembly; `S=3` and `H=3` account for security integration and a suitable public interface. `L=3` reflects continuing releases alongside an unestablished security-backport period for 3.x.
- **Go:** `T=3` credits compiled types but not exhaustiveness for all modeled states; `O=4` assumes a simple deployment but includes no measured cost for a complete forms, localization, auth and operator assembly. A small binary alone does not establish a small maintenance burden.
- **Blood:** `T=4` credits sum types with exhaustive `match`, affine and `linear` ownership, and typed `needs` and `fails` effects. Refinement types such as `type Percent = u64 where self <= 100` are checked at runtime and trap on violation, and the project documents its ownership checker as early pre-alpha, still accepting some unsafe programs. `W=3` and `P=3` credit a `@derive(http.Api)` service model with layers for test stubs, and a `sql` package with transactions, a read-only mode, a PostgreSQL pool and forward-only checksummed migrations. The stack is untested here, and no outbox or job library was found. `R=2` reflects that absence, and the documented behavior that a runtime trap in a handler exits the whole server process without running `defer` blocks or graceful drain. `S=2` credits sealed context-aware HTML escaping and secure cookie defaults, but no CSRF, session or authentication package was found. Blood's own policy states that its cryptography and TLS are unaudited and must not be used in production, and PostgreSQL SCRAM authentication relies on that cryptography layer unless another backend is provided. `H=2` reflects that the browser path, `ui.web`, depends on WebAssembly and JavaScript, while server-side forms exist in `pkg/http` with no i18n or template package found. `O=2` reflects a pre-alpha tool that ships source migrations between releases (for example `releases/migrations/to-0.0.28.blood`) and documents Windows support as experimental. `L=1` reflects the stated absence of backward compatibility before 1.0, fixes only for the latest release and `dev`, and a repository created on 2026-12-12. Blood's `ui` library is a native GPU desktop toolkit, not server-rendered HTML; its browser build, `ui.web`, is the web path.
- **Bare Node.js and WordPress:** These retain useful edge cases, not realistic finalists without a complete revised assembly. The assumptions above do not establish current package or plugin status.

{inferred: scoring matrix above (inferred); weighted arithmetic} Moving six weight points from operator/successor to typing changes Django from 76.4 to 75.2 and minimal TypeScript from 72.8 to 75.2; moving them in the other direction changes those totals to 77.6 and 70.4 respectively. This illustrates why the criterion-level tradeoffs matter more than a narrow numerical lead.

### Gates

{read: ../decisions/0010-stack-django-postgresql.md; ../specs/deletion-lifecycle.md; ../specs/archive-format.md; ../constitution/privacy-assumptions.md} The following categories reflect the earlier RFP's gates, not a new accepted gate regime. Apply the current binding specifications where older wording differs. A complete deployment, not merely a framework, must satisfy them.

Gate|Ash|Apache Causeway
-|-|-
Erasure and recovery|Insufficient evidence: scoped deletion, legal hold, hosted-output blocking, independent journal and restore rehearsal remain to be demonstrated.|Insufficient evidence: the same obligations include framework logs and command payloads.
Independent archival export|Insufficient evidence: the specified eligible public package, snapshot and privacy-revision path remain to be demonstrated.|Insufficient evidence: generated APIs are not the canonical archive; demonstrate the same independent package.
EU processing and infrastructure|Conditional on the chosen host, storage, providers, agreements and processing locations.|Conditional on the same deployment and provider evidence.
Accessible no-JavaScript public journeys|Insufficient evidence: implement and test the required accessible interface and both languages.|Insufficient evidence: test the generated or custom interface against the actual journeys.
Supported release and security process|Insufficient evidence: a security reporting policy exists, but an applicable support end date and compatible complete dependency set were not established.|Insufficient evidence: establish security-backport commitments for the selected release and dependencies.

{read: ../research/2026-12-28-stack-framework-experiments.md} These are the findings for Ash and Causeway from the requested investigation, not passes or failures for every other candidate. The [research report](../research/2026-12-28-stack-framework-experiments.md) contains the detailed gate analysis, sources and the withdrawal-confirmation comparison.

{read: Blood sources below, fetched 2026-12-30} Blood has no column in this gate table. Its documentation states that its cryptography and TLS are pre-alpha, unaudited and not for production, and its security policy supports only the latest release and `dev`. Those points would need to be resolved before a supported-release or cryptography gate could pass, and the erasure, archival and accessibility gates have no evidence beyond the component descriptions above.

## What was tested

{read: ../research/2026-12-28-stack-framework-experiments.md} Small synthetic slices exercised candidate-specific approval and parental confirmation, stale candidates and withdrawal confirmation. Django and Ash used PostgreSQL; Causeway used H2 with a security-bypassing test harness. A TypeScript control tested domain decisions without a web or database stack. The Django, Ash and Causeway runs reported 11, 8 and 9 passing tests respectively; their designs and test coverage were not identical.

{inferred: recorded experiment results and source traces (read)} The Django slice kept its decision separate from the ORM but needed an adapter and protected service boundary. Ash brought named actions, validation and policies together, while a reader still needed to trace policy, custom changes and concurrency. The Causeway slice placed its transition in a Java action, but coupled that specimen to Causeway and JPA. The experiments also exposed authorization and concurrency gaps in the example designs; they did not test a complete production workflow. The [research report](../research/2026-12-28-stack-framework-experiments.md) records the cases, boundaries, versions and setup.

{inferred: existing specifications and experiment findings (read)} For the selected stack, the useful next implementation check is a reviewable multi-record operation with exact-request authorization, concurrent database access and a restart after an external failure. Test the public-read boundary, archive release and recovery separately as required by the specifications. These are acceptance concerns for any candidate, not reasons to keep the stale prototype.

### Sources

{read: linked documents fetched 2026-12-28} These checks establish the stated features or support policies, not complete implementations or comparable end-to-end trials:

- [Django forms](https://docs.djangoproject.com/en/5.2/topics/forms/) and [localization](https://docs.djangoproject.com/en/5.2/topics/i18n/) document the relevant web building blocks; the [supported versions](https://www.djangoproject.com/download/#supported-versions) list states the release support schedule. [Django admin](https://docs.djangoproject.com/en/5.2/ref/contrib/admin/) describes a model-centric internal management tool and recommends custom views for process-centric interfaces. [Django querysets](https://docs.djangoproject.com/en/5.2/ref/models/querysets/) document row locking and the transaction-testing caveat. [django-stubs](https://github.com/typeddjango/django-stubs) is independent of Django and describes its mypy plugin and compatibility.
- [Symfony 7.4 support](https://symfony.com/releases/7.4) lists security fixes through November 2029. [Microsoft's .NET support policy](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core) includes ASP.NET Core and Entity Framework Core; candidate-specific PostgreSQL integration remains untested here.
- [TypeScript narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing) describes discriminated unions and exhaustive checking. [Node's native TypeScript guide](https://nodejs.org/learn/typescript/run-natively) distinguishes type stripping from type checking. [Fastify type providers](https://fastify.dev/docs/latest/Reference/Type-Providers/) describe schema-based inference, not privacy-safe archive mapping.
- [AdonisJS introduction](https://docs.adonisjs.com/introduction) and its [validation guide](https://docs.adonisjs.com/guides/basics/validation) describe a TypeScript-first server framework and reusable validators. Current support and security lifecycle and the complete deployment remain to be checked.
- [SvelteKit form actions](https://svelte.dev/docs/kit/form-actions) work without client-side JavaScript; [Phoenix's authentication generator](https://phoenix.hexdocs.pm/Mix.Tasks.Phx.Gen.Auth.html) offers conventional controllers as well as LiveView; [Rails Active Job](https://guides.rubyonrails.org/active_job_basics.html) describes its database-backed queue and transaction considerations. These do not prove the Guestbook's full flows.
- [SQLAlchemy's typing documentation](https://docs.sqlalchemy.org/en/20/orm/extensions/mypy.html) describes modern typed mappings without the older mypy plugin. A Python web stack using that adapter is an additional plausible option not scored here; whether it improves this project enough to justify a different web and admin assembly remains untested.

{read: candidate research performed 2026-11-15; see Git history} Earlier research consulted [Laravel's release policy](https://laravel.com/docs/releases), [localization](https://laravel.com/docs/13.x/localization) and [queues](https://laravel.com/docs/13.x/queues); [Rails maintenance](https://rubyonrails.org/maintenance); [Go's security policy](https://go.dev/security/policy); [AdonisJS internationalization](https://docs.adonisjs.com/guides/digging-deeper/i18n) and [authentication](https://docs.adonisjs.com/guides/auth/introduction); and [Fastify's support policy](https://fastify.dev/docs/latest/Reference/LTS/). These links support investigation of the candidate assemblies, not the current health of every dependency or an end-to-end guarantee. Search-only findings about WordPress and Next.js were not independently refreshed.

{read: fetched 2026-12-30; repository default branch dev, latest release v0.0.28 published 2026-12-30} Blood evidence comes from [blood-lang.org](https://blood-lang.org), the [repository](https://github.com/anomalyco/blood), its [security policy](https://github.com/anomalyco/blood/blob/dev/.github/SECURITY.md), the [language guide](https://github.com/anomalyco/blood/blob/dev/docs/guide/language.md), and the package READMEs for [ui](https://github.com/anomalyco/blood/blob/dev/pkg/ui/README.md), [ui.web](https://github.com/anomalyco/blood/blob/dev/pkg/ui/web/README.md), [http](https://github.com/anomalyco/blood/blob/dev/pkg/http/README.md), [sql](https://github.com/anomalyco/blood/blob/dev/pkg/sql/README.md), [pg](https://github.com/anomalyco/blood/blob/dev/pkg/pg/README.md) and [tls](https://github.com/anomalyco/blood/blob/dev/pkg/tls/README.md). No Blood program was compiled or run for this study, and Blood's own agent skill document could not be retrieved, so the language-level judgments are documentation-based. Repository popularity figures were not used as evidence.

## Architecture sketch (applies to any winner)

{read: ../decisions/0010-stack-django-postgresql.md; ../decisions/0006-archive-first-replaceable-application.md} The accepted baseline is a reverse proxy, one Django application, PostgreSQL, systemd timers for jobs, encrypted off-site backups and an archive exporter through the domain layer. The canonical archive format is independent of the application. This baseline does not settle the outcome of this stack review or remove the current specifications' public-read, withdrawal, restore and release requirements. The proposed comparison assumes the same broad deployment constraints for each candidate, not identical implementations.

{read: ../specs/data-model.md; ../specs/deletion-lifecycle.md; ../specs/archive-format.md} In particular, restricted public reads do not revoke already generated artifacts; backup restoration must account for independent recovery information; and edition selection, validation and release have separate boundaries.
