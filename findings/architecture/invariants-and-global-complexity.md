# Invariant ownership and global complexity

## Invariant ownership matrix

Each invariant has one owner, which defines it, and one or more enforcers, which implement it. The verification column names the layers that test it. "Mechanical" means a database or static check runs without a human. "Tested" means a test exercises the real behavior. "Judgment" means a person decides.

ID|Invariant|Owner|Enforcers|Verification|Kind
-|-|-|-|-|-
I1|Content reaches a public response only when published, not hidden, not held, with an approved baseline that has a body ([public access rule](../../docs/specs/data-model/Testimony.md#state-transitions))|lifecycle|public-read view and restricted role; editions; data URLs; search index|Exhaustive predicate-to-view conformance; role permission tests; sentinel tests on JSON, HTML and search|Tested
I2|Publication happens only for the same current candidate with approval and required consent; direct parental confirmation precedes approval when needed|lifecycle|approve and confirm operations under the lock order|Selected approval-before-confirmation, confirmation, standing authorization and stale-candidate cases; complete concurrency coverage remains open|Partly tested
I3|Withdrawn is terminal. The tombstone holds no content or identity|lifecycle|erase plan; tombstone rendering; 410 responses|State property tests; sentinel tests on tombstone and data URL|Tested
I4|Public IDs are unique, never reused, assigned at first publication, and recorded in the journal before exposure|lifecycle|sequence and unique constraint; journal high-water mark|Unique constraint test; restore test that IDs are not reassigned|Mechanical and tested
I5|Hiding, holds, account restriction and edition state are independent; each is lifted only by its own decision|lifecycle, identity|decision operations; restriction primitive|Combination tests; "resolved report then hold" test|Tested
I6|Parental path exactly when the declared band is under 16; parental fields present together and only on a confirmed parental path|lifecycle|row checks; domain check for the standing authorization|Negative constraint tests ([data model rule 4](../../docs/specs/data-model.md#constraints))|Mechanical and tested
I7|Under-16 testimony has anonymous or pseudonymous identity and no link, organization, organization type or region|lifecycle|publication gate|Property test on the gate; rejection tests|Tested
I8|Hiding blocks public access at once and invalidates derivatives|lifecycle|public-read; invalidation outbox|After-hide sweep of every public path; cache behavior (see open decision D1)|Tested, with a gap
I9|A deferred effect rechecks appeals and holds under the same lock as the effect|lifecycle|scheduled application operation|Appeal registered before application; duplicate run; race with appeal|Tested
I10|A published package changes only by privacy revision; membership is recorded at freeze|editions|freeze writes membership; supersession|Predecessor and successor comparison; membership seeding|Tested
I11|A disabled or superseded package is not served, including from a stale cache|editions|per-request download gate (ADR 0044)|Fault injection at the gate; restriction interleaved with release|Tested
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

Rows I8, I11, I12 and I13 are the ones where no test in the database can be decisive. They depend on hosting, mirrors, the journal's external durability and the restore drill. Those are the guarantees the rest of the study is careful about.

## Transversal properties

A transversal property needs more than one component to hold. The matrix shows which ones these are.

- Visibility (I1, I8, I11). The lifecycle decides, public-read enforces for reads, editions enforce for downloads, and caches sit outside all of them.
- Publication (I2, I4, I25). The lifecycle decides; the journal supports the identifier order; reporting and back-office only reach it through decisions.
- Erasure (I3, I10, I12, I13). The lifecycle erases, withdrawal orders the phases, editions block and supersede, and the journal makes erasure survive a restore.
- Exports (I14). Public-read's allow-list feeds the archive, and the archive validates.
- Localization and mail (I18). Every component that mails a person must go through notifications with an explicit locale.

Each transversal property is kept by one owner plus a set of enforcers. The enforcers may be kept honest by tests but cannot decide the property themselves.

## Irreducible global complexity

These parts cannot be moved into one component, and no amount of decomposition removes them.

G1. The candidate lifecycle. The two gates, consent paths, hiding, holds, moderation decisions and publication must be decided together, so they remain one component. Decomposing it duplicates the rule. What reduces it: a pure core, an exhaustive state space and one owner.

G2. Withdrawal across systems. Downloads, the journal, mail, caches, search engines and mirrors are outside any database transaction. The procedure can only be phased, recorded and fail-closed. What reduces it: explicit phases, idempotent steps, an erasure recorded in the journal before it commits, and a visible case. The residual is that a mirror cannot be verified.

G3. Visibility beyond the database. A view cannot revoke output that has already been generated, cached or downloaded. Only a per-request gate on downloads and a decision on caching address this. The residual is bytes already sent.

G4. The gap between snapshot and release. An edition is frozen at one instant and released later. A restriction can arrive in between. The selected per-request gate and release recheck are specified in [ADR 0044](../../docs/decisions/0044-no-shared-cache-and-per-request-downloads.md); their implementation and concurrency behavior still require verification before hosting.

G5. Recovery ordering. A database commit and an independent recovery-log write can disagree. Record erasure before its database commit, restriction or allocation before acknowledgment or exposure, and restriction lifting after the database commit, as required by the [deletion lifecycle](../../docs/specs/deletion-lifecycle.md#backups). The accepted [risk frontier](../../docs/specs/launch-risk-frontier.md#recovery) states the limits of detecting missing records and recovering data.

G6. Time-based obligations. Deadlines, grace periods and retention clocks are simple individually. Together they must survive restores without resetting. The daily job must be idempotent. The residual is operational: a missed run.

G7. Judgment. Reading a testimony, classifying a declaration, checking a display name, reviewing a language the custodian cannot read, and deciding the parental assurance are human. The system records them and gates them. The residual is error, which the review process can reduce but not remove.

G1 and G2 set the size of what cannot be decomposed. G3 to G5 require coordinated implementation against their governing decisions. G6 and G7 are operational and judgmental.
