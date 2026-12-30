# Invariant registry

Issue: none

Basis: the invariant ownership matrix of the [architectural decomposition study](../../findings/architecture/invariants-and-global-complexity.md), adopted here. The study is informative once this registry is adopted.

Cross-component invariants have one stable ID each. Code, comments, tests and documentation cite the ID, so that a rule can be found from any of them.

## Rules

1. IDs are `I` followed by a number. A new invariant takes the next number at the end of the table.
2. An ID is never renumbered, reused or deleted. A retired invariant stays in the table, with `Retired` and its reason in the Invariant column. Citations of a retired ID are removed when it is retired.
3. Cite an invariant in a comment, a docstring or a test name as `invariant I12`. In a test name, write `invariant_i12`. The test that enforces an invariant cites its ID.
4. Each invariant has one owner, which defines it, and one or more enforcers, which implement it.
5. Constraints on a data model page are not registered here. They are cited by object and number, for example `Testimony constraint 2`, and their numbers change only when the page changes.

## Registry

ID|Invariant|Owner|Enforcers|Verification|Kind
-|-|-|-|-|-
I1|Content reaches a public response only when published, not hidden, not held, with an approved baseline that has a body ([public access rule](data-model/Testimony.md#state-transitions))|lifecycle|public-read view and restricted role; editions; data URLs; search index|Exhaustive predicate-to-view conformance; role permission tests; sentinel tests on JSON, HTML and search|Tested
I2|Publication happens only for the same current candidate with approval and required consent, whichever arrives second|lifecycle|approve and confirm operations under the lock order|Both orders; simultaneous independent connections; stale candidate|Tested
I3|Withdrawn is terminal. The tombstone holds no content or identity|lifecycle|erase plan; tombstone rendering; 410 responses|State property tests; sentinel tests on tombstone and data URL|Tested
I4|Public IDs are unique, never reused, assigned at first publication, and recorded in the journal before exposure|lifecycle|sequence and unique constraint; journal high-water mark|Unique constraint test; restore test that IDs are not reassigned|Mechanical and tested
I5|Hiding, holds, account restriction and edition state are independent; each is lifted only by its own decision|lifecycle, identity|decision operations; restriction primitive|Combination tests; "resolved report then hold" test|Tested
I6|Parental path exactly when the declared band is under 16; parental fields present together and only on a confirmed parental path|lifecycle|row checks; domain check for the standing authorization|Negative constraint tests ([data model constraints](data-model.md#constraints))|Mechanical and tested
I7|Under-16 testimony has anonymous or pseudonymous identity and no link, organization, organization type or region|lifecycle|publication gate|Property test on the gate; rejection tests|Tested
I8|Hiding blocks public access at once and invalidates derivatives|lifecycle|public-read; search index|After-hide sweep of every public path. No shared cache exists to purge ([ADR 0044](../decisions/0044-no-shared-cache-and-per-request-downloads.md))|Tested
I9|A deferred effect rechecks appeals and holds under the same lock as the effect|lifecycle|scheduled application operation|Appeal registered before application; duplicate run; race with appeal|Tested
I10|A published package changes only by privacy revision; membership is recorded at freeze|editions|freeze writes membership; supersession|Predecessor and successor comparison; membership seeding|Tested
I11|A disabled or superseded package is not served, including through a direct package URL|editions|per-request download gate ([ADR 0044](../decisions/0044-no-shared-cache-and-per-request-downloads.md))|Fault injection at the gate; restriction interleaved with release|Tested
I12|A withdrawal reaches live pages, search, containing packages and the withdrawal list; the erasure is recorded in the journal before it commits|withdrawal|phases; journal; gate|Phase fault injection; replay of an older snapshot; mirror notification is not verifiable|Tested, partly external
I13|Restore keeps the service offline without a verified journal; replay is idempotent; IDs, closed accounts and retention clocks are not reset|recovery-journal, withdrawal|restore procedure|Synthetic replay tests; restore drill on infrastructure|Tested, manual drill
I14|Exports contain no private field, secret or account data|archive, public-read|allow-list projection; archive validation|Sentinel values in real packages; source-to-output checks|Mechanical and tested
I15|The identification store has no reference to accounts, testimonies or revisions, and is not used for sign-in or moderation|identity|schema without references; read path restricted to the legal request command|Schema test for absent references; access-path test|Mechanical and tested
I16|Every retention category has a period and a mechanism; the daily job is idempotent and reports counts only|composition, owners|owners' operations called by the job|Category-to-job conformance list; repeated-run test|Tested
I17|Every field has an explained policy; unknown policy names are rejected|each component|conformance check of the data model tables against models and allow-lists|Mechanical: parse the specification tables and compare|Mechanical
I18|Each transactional message exists in French and English; each send names its locale; no ambient fallback|notifications|catalogue with required locale parameter|Completeness test per message name; signature without default|Mechanical and tested
I19|Rendering passes no raw HTML, no non-http links, no images, and rebases headings|rendering|sanitizer; renderer rules|Hostile corpus; property tests on output|Tested
I20|Instants are UTC; public dates carry no time of day; edition period comes from `received_at`; public IDs match the canonical spelling|shared|shared types|Boundary tests near midnight and 31 December; exact-match tests|Mechanical and tested
I21|Irreversible self-service actions need a magic link or sign-in within 15 minutes; hiding needs only a session|identity|verify-freshness primitive|Unit tests per action|Tested
I22|The sign-in response is the same whether or not the account exists|identity|single response path|Response comparison tests|Tested
I23|Derived identifiers and token hashes are keyed; no unkeyed hash of a small input space|identity|keyed helper, the only hashing path|Unit tests; review against the shared-mechanism table|Mechanical and reviewed
I24|Reports never hide or hold automatically, and counts never decide|reporting, lifecycle|intake without state writes|State tests after an urgent report|Tested
I25|Decisions bind to the exact candidate; a newer edit supersedes an earlier one|lifecycle|stale check under lock|Race tests with an open decision on an older candidate|Tested
I26|Case history separates attempts from completions and copies no content|back-office|event schema; primitives|Schema test; no-content tests on case events|Mechanical and tested

## Checks

The consistency check is specified here and not yet written. Its planned form is `scripts/check_invariants.py`, run as `uv run --locked python scripts/check_invariants.py`. It reads Markdown tables with `markdown-it-py`, which the project already depends on. It exits with a nonzero status and reports each finding with its file, ID and rule when:

1. An ID in this table is duplicated or malformed.
2. An invariant ID cited in `app/`, in tests or in `docs/` is absent from this table, or is cited outside this table after it is retired.
3. A registered invariant that is not retired is cited by no test.
4. A `ref(...)` field on a data model page has no row in the [references table](data-model.md#references-and-deletion), or a row names a field that no page defines.
5. A constraint line on a data model page names a state value of its own object, from that object's `state` field.

Findings 4 and 5 check the rules in [Constraints](data-model.md#constraints) and [references](data-model.md#references-and-deletion). A failing check blocks the commit in the same way as the other checks in [AGENTS.md](../../AGENTS.md).
