# Live website design

This specification governs the live website, not the unstyled prototype or the plain offline HTML in editions. The archive is the primary deliverable; the website's visual design must remain replaceable without changing testimony or archive contracts.

## Reading and visual hierarchy

The interface is neutral and unassuming. Testimony text is the visual priority; navigation and metadata remain legible without competing with it. Use no shadows, blurs or animations, including theme transitions. The light theme starts with white `#fff` and near-black text `#111`. The dark theme starts with a muted green-black `#101816`, off-white text `#e8eee9` and border lines `#aebdb6`: enough hue to evoke a chalkboard without making green a prominent accent. These are starting tokens to evaluate against real testimony content, not a requirement to add a stronger brand color. Both themes must maintain readable contrast and visible keyboard focus.

Use a small set of semantic surface levels to distinguish major areas, such as a header, form or control group, only where separation helps. Do not assign a new background level to every nested block. Links in prose remain visibly identifiable without relying on color alone. Buttons and menus use simple borders and clear active, hover, disabled and focus states. Privacy controls and settings may use dedicated pages. Tables and grids use horizontal separators rather than boxed cells.

Use one restrained steel-blue accent: `#315f78` on light surfaces and `#9ac7d8` on dark surfaces. It is for links, selected states and focus, not broad backgrounds or decoration. Ordinary prose links are underlined at rest; hover and focus may strengthen the underline. Primary actions use an accent fill with white text in light mode or dark text in dark mode. Secondary actions retain the surface background, a visible border and the ordinary foreground. Destructive actions use explicit words and confirmation, not color alone. Buttons, menu items and inputs keep the same text scale and spacing rhythm; hover and pressed states change fill or border immediately, without transitions. Disabled controls remain legible and are not mistaken for active controls. Inputs have visible labels, borders and focus outlines. Menus are opaque surfaces with simple borders or horizontal separators, never floating cards with shadows.

Start body text at the browser's default `1em` and use a `1.5` line height. Use a restrained type scale, initially `1`, `1.125`, `1.25` and `1.5`, with larger display text only where the page hierarchy needs it. Use a coherent spacing scale, initially `0.25`, `0.5`, `0.75`, `1`, `1.5`, `2` and `3` times the base size: root-relative units for page-wide rhythm and `em` for spacing that should follow a component's text size. Start control radii at `0.25em`; larger containers may use `0.5em`. Nested rounded surfaces use concentric radii: an inner radius does not exceed the outer radius minus their inset. Square corners are appropriate where no rounding is needed. Avoid arbitrary one-off dimensions.

Testimony text uses the available reading width with responsive side gutters, not a fixed `ch` cap or centered narrow column. On small screens, retain comfortable gutters without horizontal scrolling. A reader-adjustable width control is not part of the first release. Styles for rendered CommonMark cover paragraphs, headings, lists, links, blockquotes, code and preformatted text, and horizontal rules. They share the site's type, spacing and color tokens while respecting the testimony's heading structure. The testimony renderer does not gain Markdown extensions for styling purposes.

## Themes and controls

Offer system, light and dark modes in a three-state selector that stays visible at the top right of the page. System is the default and follows `prefers-color-scheme`, including changes while a page is open. An explicit light or dark choice overrides it and is saved in local storage. The selector uses icons with accessible names and exposes the selected state; it supports keyboard operation and a visible focus indicator. The portfolio selector is an interaction reference, not a code dependency.

The page remains readable and functional without JavaScript. In that case the CSS follows the system preference and the override control may be unavailable, but it must not suggest a choice was saved. The theme script is a small first-party external file, with no inline script or event handler. Apply a stored override early enough to avoid an avoidable wrong-theme flash. Do not store testimony content or other personal data with the preference.

## Multilingual fonts

Self-host Noto Sans for the French and English interface and prepare the available Noto Sans script families, including CJK language variants, before launch. Noto is a coordinated collection of script-specific families, not one universal font file. Prepare the web font inventory and CSS once rather than making every new testimony a font-deployment task. Use web-appropriate subsets and `unicode-range` so a reader downloads only font files needed by text on the page, not the whole collection. Use the declared language tag for language-sensitive selection, especially CJK variants. Keep a generic sans-serif fallback if a Noto font is unavailable or does not cover a character. Do not add a script field to the archive record for this presentation concern.

Font files and CSS are first-party static assets. No browser request to a third-party font service is needed. Coverage is checked as part of the launch typography work, not at each publication. A script without an available Noto Sans face or an unsupported character remains readable through system fallback; this does not block publication.

The `Testimony.language` tag is contributor-declared and remains the language of the current original text. A contributor may update it when editing a testimony; the change is reviewed with the candidate revision and becomes public only on approval. The page marks the testimony text with its language tag. Mixed-language passages may still rely on character-level font fallback because CommonMark provides no language-span annotation.

## CSS boundary and offline editions

Use semantic HTML and style elements directly where their meaning is stable. Add classes only for meaningful roles or states, not to name a particular ruleset or layout value. Keep the stylesheet organized around tokens, base text, reading content and controls so it can be replaced without restructuring testimony markup. Native CSS features, including nesting, are sufficient; Sass is not required.

Edition HTML remains plain, self-contained and readable from the file system without network access. It does not import the live site's stylesheet, theme selector or web fonts. The canonical testimony is still its source text and data record, not the live presentation.
