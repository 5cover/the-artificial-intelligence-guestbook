# Provisional rendering contract

This contract is provisionally frozen for the rendering component only. It does not declare the application baseline or any other component ready. The [independent review](rendering.md) records the findings and evidence limits. Changes to this contract require review; changes to private implementation do not, provided the contract and applicable requirements continue to hold.

## Interface

`render_markdown(source: str, heading_base: int = 1) -> str` returns sanitized HTML derived from CommonMark source. `heading_base` must be positive; a nonpositive value raises `ValueError`. Raw HTML is displayed as text, images are replaced by their alternative text, and links use only HTTP or HTTPS with the required relation attributes. Source headings are raised by the base; levels above six use the specified accessible heading representation.

`rendered_text(source: str) -> str` extracts whitespace-normalized visible text from the same sanitized rendering. Link destinations are not added as searchable words. Neither operation changes its input, accesses persistence or makes a network request. Exceptions other than the stated base error are not converted into successful results.

## Ownership and dependencies

Rendering owns the conversion rules, but does not validate submission authorization, body length, language, content provenance, browser policy or where a result is published. It depends on the locked CommonMark parser and HTML sanitizer, and requires their behavior to continue satisfying the [testimony text format](../../docs/specs/data-model/Testimony.md#text-format) and invariant I19. No transaction or callback is involved. Callers must supply the correct source and context base.

## Evidence and limits

{verified: uv run --locked pytest app/archive_service/tests/test_rendering_component_review.py -q}
The focused suite passed 46 tests after the alternative-text and heading-base corrections. It exercises hostile input, generated strings and heading levels, but is not exhaustive CommonMark or browser verification. The alternative-text implementation was changed without editing consumer code; the same regression suite and full application suite passed afterward. No dependency substitute was introduced; tests exercise the installed parser and sanitizer.

{unverified}
Browser and content-security-policy behavior, dependency vulnerability status, real-site presentation, archive integration and deployed search remain outside this freeze. A failure in a dependency or a changed context requirement requires reopening the contract and relevant integration checks.
