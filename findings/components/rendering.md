# Rendering component review

## Scope and disposition

{read: app/archive_service/rendering.py; docs/specs/data-model/Testimony.md, Text format; docs/specs/invariants.md, I19} This independent assessment covers the existing renderer's security and correctness against the named testimony text-format contract and invariant I19. Requirements were derived from these contracts, not from existing tests, implementation rationale, reconciliation reports or other component findings. This document is nonbinding. It does not authorize fixes or changes to accepted specifications.

{inferred: implementation read and independent tests verified below} **Disposition at independent review: complete, retaining the current library-based design. Freeze readiness at review: not ready.** The renderer and second-barrier sanitizer are worth retaining. The initial review reproduced an alternative-text preservation defect. Replacement is not supported by this evidence. A subsequent parent-agent correction is distinguished below from the original assessment.

## Findings before fixes

### RND-1: alternative text is interpreted as HTML

{verified: direct render_markdown/rendered_text probes and test_image_alternative_text_is_preserved} Image alternative text loses literal content. The image renderer receives decoded text from `renderInlineAsText`, then calls `nh3.clean(text, tags=set())`. The sanitizer interprets angle-bracket text as HTML rather than preserving it as literal text.

Source|Expected visible alternative text|Actual visible text
-|-|-
`![a &lt;b&gt;bold&lt;/b&gt;](https://example.test/a)`|`a <b>bold</b>`|`a bold`
`![a <script>alert(1)</script> z](https://example.test/a)`|`a <script>alert(1)</script> z`|`a z`

{inferred: verified output and read Testimony text-format rules 2, 3 and 7} This is a correctness defect with potential content loss, not an observed executable-markup escape. The displayed testimony and its derived searchable text both lose contributor-authored text. It conflicts with the requirement to show images as their alternative text and with literal handling of raw HTML. Completion should preserve alternative text through correct HTML text encoding, then rerun the independent preservation cases. No runtime fix was made.

### RND-2: heading-base responsibility is not explicit

{verified: direct render_markdown probes} `render_markdown("# x", 0)` emits `<h1>x</h1>`, and base `-1` emits plain `x` after sanitization. Positive bases in the independent test matrix rebase correctly, including levels above six.

{read: Testimony text-format rule 8; app/archive_service/rendering.py} The contract requires headings not to repeat the page's `h1`, but does not state the accepted range for a context's base. The renderer accepts an integer without validating that precondition.

{inferred: verified boundary behavior and read contract} Treat this as a configuration-contract gap, not a proven caller defect. Before freeze, establish whether a positive base is guaranteed by the caller contract or should be enforced here. Caller inspection was outside the supplied input boundary. This finding does not authorize a new public interface or a binding-document change.

## Actual interface and failure behavior

{read: app/archive_service/rendering.py} Public signatures are:

```python
render_markdown(source: str, heading_base: int = 1) -> str
rendered_text(source: str) -> str
```

{read: app/archive_service/rendering.py} `_renderer(heading_base: int) -> MarkdownIt` is a private cached factory. `_TextExtractor` is a private `HTMLParser` subclass. `TAGS` and `ATTRIBUTES` are module-level mutable allow-lists. The cached MarkdownIt instances are also mutable; there is no evidence in this input set of an external mutation, and no caller or concurrent-use claim is made.

{read: app/archive_service/rendering.py} `render_markdown` parses with the CommonMark preset and raw HTML disabled, replaces heading and image rules, permits only explicit HTTP/HTTPS links during parsing, and sanitizes the resulting HTML. The sanitizer adds `rel="ugc nofollow noopener"`. `rendered_text` parses that sanitized HTML and collapses whitespace, excluding link destinations. Neither function changes the source string or persists results. The only internal lasting mutation is the renderer cache and its initialization; the extractor's accumulated parts are local to each call.

{read: app/archive_service/rendering.py} Exceptions are not caught or translated. Source length, trimming, nonblank-body validation and heading-base range are not explicitly checked here. Type annotations are not runtime validation. Invalid input or dependency failures propagate to the caller. The unbounded cache retains one renderer per distinct base. Whether callers constrain the base, handle exceptions or validate testimony bodies remains outside this assessment.

## Dependency isolation

{read: app/archive_service/rendering.py} Direct dependencies are Python's `functools`, `html.parser` and `typing`, plus `markdown_it.MarkdownIt` and `nh3`. There is no Django, ORM, SQL, database, filesystem or network dependency in this module. CommonMark parsing and HTML sanitization remain delegated to libraries rather than custom parsers.

{verified: uv run --locked python installed dependency inspection} Installed versions were markdown-it-py 4.3.0 and nh3 0.3.8. The installed MarkdownIt link-validation method and `nh3.clean` signature were inspected. No dependency was installed or changed for this review. Current maintenance status, upstream vulnerability reports and full dependency internals were not audited.

## Contract coverage

{read: named contracts; verified: independent test suite below}

Requirement|Component evidence|Boundary or gap
-|-|-
CommonMark without extensions|CommonMark preset; basic table non-rendering probe|Not the complete CommonMark 0.31.2 conformance corpus
Raw HTML displayed literally|HTML disabled; literal-markup probe and hostile corpus|Image alternatives have RND-1
No images; preserve alternatives|No image elements in tested outputs; ordinary alternative preserved|RND-1 blocks complete correctness
Only HTTP/HTTPS links and required relation|Hostile-scheme corpus and generated-output attribute checks|No browser-level URL-navigation assessment
Library parser and allow-list sanitizer|Direct imports and sanitizer call|No current upstream security advisory check
Write/Preview tabs and reading interface|Not a responsibility of this module|UI integration not inspected
Search uses rendered text|`rendered_text` derives text from sanitized rendering; visible-text test|Actual search-vector integration not inspected
Heading rebase and accessible overflow|Thirty combinations covering source levels 1-6 and bases 1, 2, 5, 6, 12|RND-2; no context caller inspection
Body size, trimming, language and archive source|No enforcement or serialization here|Validation and integration outside supplied inputs
Invariant I19|Hostile corpus and generated-output property test|Bounded test evidence, not proof for every input

## Independent verification

{verified: uv run --locked pytest app/archive_service/tests/test_rendering_component_review.py -q, exit 0} The targeted suite completed with **42 passed and 2 strict expected failures**. Expected failures document RND-1 and do not count as corrected behavior. The generated-output test used 150 examples with strings up to 300 characters; the heading matrix used thirty combinations. Hostile inputs include raw script/image/SVG markup, event attributes, entity-obfuscated JavaScript, data, VBScript, mail, protocol-relative and relative URLs. Output checks reject active/image elements, event attributes and non-web link destinations, and require the exact link-relation token set.

{verified: uv run --locked ruff check app/archive_service/tests/test_rendering_component_review.py, exit 0; uv run --locked ruff format --check app/archive_service/tests/test_rendering_component_review.py, exit 0} Targeted lint and format checks passed. Ruff formatting was applied to the new independent test file. No runtime code, dependency or binding document was changed.

{read: parent-agent notification during review} After the initial independent findings, the parent agent reported correcting RND-1 with `html.escape` and removing the two expected-failure markers. These runtime and test-marker changes were not made by this reviewer.

{verified: repeated targeted pytest, Ruff lint, Ruff format check and mdlint check on findings/components/rendering.md} On the subsequently updated checkout, the same targeted pytest command exited 0 with **44 passed**. Targeted Ruff lint and format checks also exited 0. The report's Markdown check exited 0 after correcting one missing blank line before a table. This verifies the reported correction against these independent regressions, but is not a new independent implementation review or full application freeze approval.

{unverified} This review does not establish full CommonMark conformance, browser rendering, CSP enforcement, resource-exhaustion limits, dependency vulnerability status, real caller preconditions, search integration or edition integration. No database or full application test suite was run. There is no visual claim: neither a harness nor a real-site browser check was performed.

## Completion boundary

{inferred: initial RND-1 reproduced and subsequently passing regressions verified; RND-2 boundary behavior verified; integration gaps stated above} Retain the renderer and sanitizer design. The subsequent correction passes the independent alternative-text regressions; establish the heading-base precondition and check consuming context bases within the separate integration scope before final freeze approval. Retain the hostile corpus. No replacement, additional runtime fix, public-interface change or binding-document amendment is approved by this assessment.
