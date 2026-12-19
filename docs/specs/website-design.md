# Live website design

This specification governs the live website, not the unstyled prototype or the plain offline HTML in editions. The archive is the primary deliverable; presentation must remain replaceable without changing testimony or archive contracts.

## Principles

- Keep the interface neutral and unassuming. Testimony text has visual priority; navigation and metadata remain legible without competing with it.
- Use no shadows, blurs or animations, including theme transitions.
- Use semantic HTML and few classes. A class names a meaningful role or state, not a particular color, dimension or ruleset.
- The site remains readable and functional without CSS or JavaScript.

## Color and surfaces

| Role | Light | Dark | Use |
| --- | --- | --- | --- |
| Canvas | #fff | #101816 | Main reading surface. The dark green-black is a muted chalkboard hue, not a prominent brand color. |
| Text | #111 | #e8eee9 | Testimonies, interface labels and primary icons. |
| Border | #707876 | #aebdb6 | Dividers, control outlines and off-white chalkboard lines. |
| Accent | #315f78 | #9ac7d8 | Links, selected states and focus, not broad decoration. |
| Raised surface | #f3f5f4 | #18221f | Major blocks such as navigation, a form or a control group when separation helps. |
| Nested surface | #e9edeb | #202d29 | A second level only when a major block contains another distinct working area. |

These are starting colors to evaluate against real testimony content. Keep contrast readable in both themes. Do not assign a new background level to every nested element. A surface level conveys structure, not importance or popularity.

## Typography and layout

Self-host Noto Sans, the family covering Latin, Greek and Cyrillic, for the interface and for testimonies in those scripts. Font files and CSS are first-party static assets; the browser makes no font-service request, such as to Google Fonts. Text in any other script uses the reader's system sans-serif fonts. Such a testimony therefore looks inconsistent with the site's typography until its Noto family is added, which happens when a published testimony needs it rather than in advance. Noto is a collection of script-specific families, not one universal file, so a family added later is self-hosted the same way, with `unicode-range` so that a reader downloads only the files needed by text on the page, and with the approved revision's language tag for language-sensitive selection such as CJK variants. System fallback keeps unsupported characters readable and never blocks publication. No script field is added to the archive record for presentation.

| Role | Starting rule | Use |
| --- | --- | --- |
| Body text | Browser-default 1em, line height 1.5 | Testimony and ordinary page prose. Preserve browser text-size preferences. |
| Page heading | 1.5 times base size | Identify the page without overpowering the testimony. |
| Section heading | 1.25 times base size | Divide major content areas. |
| Minor heading | 1.125 times base size | Subsections where semantic headings are appropriate; do not enlarge every label. |
| Inline gap | 0.25em | Space an icon from its label or closely related inline controls. |
| Control padding | 0.5em vertically, 0.75em horizontally | Buttons, inputs and menu items; scale with their text. |
| Group spacing | 1rem | Related fields or controls. |
| Section spacing | 2rem | Distinct content sections; use more space only when hierarchy needs it. |
| Page gutters | Responsive, at least 1rem | Keep text off viewport edges without centering it in a narrow column. |

The testimony uses available width inside the page gutters, with no fixed `ch` cap or reader width setting in the first release. Avoid horizontal page scrolling on small screens; long unbroken content may scroll within its own area. Use root-relative spacing for page rhythm and `em` for dimensions that should follow local text size. Controls start with a 0.25em radius and larger containers may use 0.5em. Where rounded surfaces nest, the inner radius does not exceed the outer radius minus their inset. Square corners are fine when rounding adds nothing.

## Elements and interaction

| Element | Treatment |
| --- | --- |
| Prose link | Underlined at rest, in the accent color; hover and focus strengthen the underline. Never identify a link by color alone. |
| Primary action | Solid accent fill with white text in light mode or dark text in dark mode. Reserve for the main action in a group. |
| Secondary action | Surface fill, foreground text and a visible border. |
| Destructive action | Explicit words and confirmation; color is not the only warning. |
| Input and selector | Visible label, border, readable value and clear keyboard focus outline. |
| Menu | Opaque surface with simple borders or horizontal separators, never a floating shadowed card. |
| Table or grid | Horizontal separators, aligned content and clear headers; no full cell boxes. |
| Disabled control | Legible but visibly unavailable, without looking selected or active. |

Hover, pressed and selected states change fill, border or underline immediately, without transitions. Focus remains visible on every interactive element. Privacy controls and settings may use dedicated pages rather than dense overlays.

The site uses one coherent set of semantic element styles for authored content and ordinary pages, not a separate Markdown stylesheet. Rendered testimony receives only context-specific rules needed for its place in the page, such as vertical rhythm; it does not have a different visual vocabulary. Do not enumerate Markdown constructs here or add renderer extensions for styling. The [testimony text format](data-model/Testimony.md#text-format) remains CommonMark without table extensions, so an authored table is not rendered as an HTML table. The table treatment above applies to site tables and grids.

## Content cards

Use the same lightly bordered, rounded rectangle for testimonies and context pages in listings. Each card is one link to the full page, with a visible hover and keyboard focus state and no separate button or nested controls. Testimony cards show the chosen attribution, publication date, original language and opening text. Context cards show the page title, relevant metadata and opening text.

Give cards a uniform height, starting at `18rem`, including padding and metadata. Let metadata wrap and clip only the text preview. At narrow widths or enlarged text sizes, increase the shared height if needed to keep metadata readable. Short text uses only the space it needs; leave the rest empty. When the preview is clipped, end it with an ellipsis. Do not add an ellipsis when the entire text fits.

Use the author's own words for the preview. Testimony cards draw from the current approved body and use the same public access rule as the full testimony. Do not ask contributors for a card title or summary, and do not generate or store a separate summary. The full page is not height-limited.

## Themes and language controls

Offer system, light and dark modes in a three-state selector that stays visible at the top right of the page. System is the default and follows `prefers-color-scheme`, including changes while a page is open. An explicit light or dark choice overrides it and is saved in local storage. The selector uses icons with accessible names and exposes the selected state; it supports keyboard operation and a visible focus indicator. The portfolio selector is an interaction reference, not a code dependency.

Without JavaScript, the CSS follows the system preference and the page remains usable. The override control may be unavailable, but it must not suggest a choice was saved. Use a small first-party external theme script, no inline script or event handler, and apply a stored override early enough to avoid an avoidable wrong-theme flash. Do not store testimony content or other personal data with the preference.

The selected approved revision supplies the contributor-declared language of the current original text. The page marks the testimony text with that language tag. Mixed-language passages may rely on character-level font fallback because CommonMark provides no language-span annotation. Interface language is independent of testimony metadata: start from the browser's preference, with an explicit way to switch between French and English. Do not collect a contributor's other languages merely to choose the interface language.

## Footer

Every page's footer links to the public source repository, <https://github.com/5cover/the-artificial-intelligence-guestbook>, with the literal label "Source code" in English and "Code source" in French. The repository also holds the edition signing key ([identifiers](identifiers.md#edition-signing-key)) and the project's documentation.

## CSS boundary and offline editions

Style semantic elements directly where their meaning is stable. Keep CSS organized around colors, type, layout and controls so it can be replaced without restructuring testimony markup. Native CSS features, including nesting, are sufficient; Sass is not required.

Edition HTML remains plain, self-contained and readable from the file system without network access. It does not import the live site's stylesheet, theme selector or web fonts. The canonical testimony is still its source text and data record, not the live presentation.
