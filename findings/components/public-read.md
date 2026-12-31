# Public-read component review

This independent review covers the live public projection, discovery, routes, public SQL views and their use in edition selection. It is an assessment, not an accepted specification or authorization to change the implementation. The review does not establish production readiness.

## Contracts and dependencies

{read: ../../docs/specs/data-model.md, ../../docs/specs/data-model/Testimony.md, ../../docs/specs/identifiers.md, ../../docs/specs/browsing-and-filters.md, ../../docs/specs/invariants.md} The public access rule admits only published testimonies without contributor hiding or a legal hold, and only their approved public revision. Invariant I1 requires the rule and a restricted database role; I8 requires immediate blocking and invalidation on hiding; I14 excludes private fields, secrets and account data from exports. Canonical public IDs are positive ASCII decimal strings without leading zeros. Public endpoints include individual HTML and JSON, a metadata index, and a withdrawal list. Discovery uses public text and chosen display names, combined filters, and `noindex` on filtered or searched results.

{read: ../../app/archive_service/migrations/0001_public_views.py, ../../app/archive_service/projection.py, ../../app/archive_service/discovery.py, ../../app/archive_service/views.py, ../../app/archive_service/capture.py} Four non-materialized SQL views expose eligible public testimony, its published timeline, withdrawn IDs and their edition memberships. The live routes use a configured public database alias and an edition gate, a database row lock shared with protective operations. Projection builds a public record from view columns, and the same projection is used for edition capture. The correctness of the gate depends on every relevant writer honoring it and on the database transaction isolation described in capture; this review did not establish that for every writer.

## Findings

### High: Edition capture leaves the required public-read boundary

{read: ../../docs/specs/data-model.md, ../../app/archive_service/capture.py, ../../app/archive_service/projection.py} The public-read contract requires new-edition selection to read through the restricted view and role, not underlying tables. `capture_edition` selects IDs through the view using the default connection, then queries `Testimony` and its related revisions and consent with the default role, and `public_record` also defaults to that role. The query filters the eligible IDs and the final record uses the view, so this is not by itself proof of a private-field leak; the database permission boundary and stated separation are nevertheless absent from this path. Establish a conforming selection and independently verify permissions and output before treating I1 or I14 as closed.

### High: No independent domain eligibility predicate or conformance proof was found

{read: ../../docs/specs/data-model.md, ../../docs/specs/invariants.md, ../../app/core/domain.py, ../../app/archive_service/migrations/0001_public_views.py, ../../app/archive_service/tests/test_capture.py} The specification requires domain-defined eligibility independent of persistence, plus verification of adapter results against it. The reviewed domain module supplies candidate and installation decisions, not a public eligibility predicate; the SQL view contains the access conditions and additional consent and completeness checks. The capture tests cover selected examples, not exhaustive predicate-to-view equivalence. This is a missing required independence and assurance mechanism, not proof that the view currently exposes an ineligible record. Search was bounded to `app/core` and the public-read tests.

### Medium: Eligible bodies with missing derived search text are not searchable

{read: ../../app/archive_service/discovery.py, ../../app/archive_service/migrations/0001_public_views.py, ../../app/core/models.py, ../../app/core/operations.py} The view permits a null `search_text`; the field is nullable, and discovery replaces null with an empty string in the full-text vector. Thus an otherwise eligible body with null derived text cannot match its body words, although listing rendering falls back to deriving a preview from the body. The normal publication path writes the derivative, but the boundary does not require or rebuild it, and existing capture test fixtures have eligible rows without it. This conflicts with searching the current public text. No end-to-end search test for this state was run.

### Medium: Valid stored public IDs can break the listing

{read: ../../docs/specs/identifiers.md, ../../app/core/models.py, ../../app/archive_service/migrations/0001_public_views.py, ../../app/archive_service/discovery.py} The ID specification has no signed-64-bit upper bound, and the model permits 30 characters. The view accepts canonical positive decimal values, but discovery orders using `public_id::bigint`. An otherwise eligible ID greater than PostgreSQL's signed bigint maximum can make listing queries fail instead of sorting by public ID. This is a boundary mismatch, not an observed production failure; the normal allocator's practical range was not established in this review.

### Medium: The live testimony page omits required elements

{read: ../../docs/specs/data-model/Testimony.md, ../../docs/specs/data-model/PublicIdentity.md, ../../app/archive_service/templates/archive_service/testimony.html} The specification requires a short invitation to sign before the body and says a supplied region is shown on the testimony page. The template renders neither. The public JSON projection does include region when supplied. No visual browser or real-site assessment was made.

## Security and verification limits

{read: ../../docs/procedures/configure-database-roles.md, ../../app/archive_service/management/commands/check_public_reader.py, ../../app/guestbook/settings_test.py} Production settings require a distinct public-reader login, and the management command checks effective relation privileges in the current schema. The role procedure is explicitly draft and requires a separate private-table denial test. Test settings set `PUBLIC_READ_DATABASE` to `default`, so the passing endpoint tests do not establish restricted-role enforcement, production grants, inherited privileges, or deployment behavior. The checker itself is not a complete server-compromise boundary: the public process also uses a writer connection, and the procedure excludes database operators and decrypted backups from its guarantee. Proxy logging and canary checks, public cache configuration, and already-delivered copies remain outside this review.

{read: ../../app/archive_service/tests/test_capture.py, ../../app/archive_service/tests/test_discovery.py} The selected tests exercise sample hidden, withdrawn, search, combined-filter, HTML and JSON cases, and inspect view columns for selected private names. They do not prove an exhaustive I1 truth table, all-path I8 post-hide concurrency, actual restricted-role denials, or I14 sentinel checks across real exported packages. A view-column check is not equivalent to checking every downstream serialized output.

{verified: uv run --locked --env-file .env pytest app/archive_service/tests/test_discovery.py app/archive_service/tests/test_capture.py -q} The bounded command exited 0: 14 tests passed. It exercised the named tests using the documented local `.env` configuration and test settings. It did not exercise a production-like reader role, the real site, real packages or all other test suites.

## Freeze readiness

{inferred: findings above, read and verified as marked} Not ready to freeze this component as conformant: the edition-selection boundary and independent eligibility conformance are unresolved, and the concrete search, identifier and page gaps remain. Retain the view/projection structure as an evaluated starting point, not a claim of approved architecture. Resolve findings through the project's normal decision and implementation process, then run predicate-to-view, role-denial, hide-race and output-sentinel checks against the actual shipped paths.
