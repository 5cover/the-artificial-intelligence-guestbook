# 0017. Development environment and unstyled prototype baseline

Issue: #21

## Context

The implementation runs on the stack in [ADR 0010](0010-stack-django-postgresql.md), and needs fixed tool choices so that it does not reopen them. The prototype starts with no CSS at all, which forces an interface that works without it, and allows JavaScript only where necessary, since the application is server-rendered. This is a constraint on the prototype, not a decision to launch without CSS; the [live website design](../specs/website-design.md) governs launch presentation.

## Decision

1. **Python and dependencies:** Python 3.12 or later. Dependencies and the virtual environment are managed with uv, with `pyproject.toml` and a committed `uv.lock`.
2. **Libraries:** Django `~=5.2`, psycopg 3, markdown-it-py, nh3, jsonschema and bagit, with their pinned versions in `pyproject.toml` and `uv.lock`. Others only when a specification requires them.
3. **Quality tools:** pytest with pytest-django, and Ruff for linting and formatting. Every constraint in the data model has a test ([data model](../specs/data-model.md)).
4. **Database:** Local development and tests require PostgreSQL 17 or later, never SQLite, because the constraints, search and time semantics depend on PostgreSQL. The production target remains PostgreSQL 18 ([ADR 0010](0010-stack-django-postgresql.md)).
5. **Configuration:** settings read from environment variables, with a `.env` file for local development that stays ignored. Email uses Django's console backend locally.
6. **Layout:** the Django project lives in `app/`, with `manage.py` and a `guestbook` package containing the settings and one Django app per domain area (accounts, testimonies, moderation, reports, publication, exports). The archive schemas stay in `archive/schema/` and are read from there.
7. **Unstyled prototype as an evaluation method.** Prototype pages deliberately send no stylesheet or `style` attribute so functionality and semantic HTML can be evaluated independently of presentation. This is not a security requirement or a restriction on the launch site. The baseline mechanisms are HTML:
   - folded timelines and citation tabs use `<details>`;
   - the editor's "Write" and "Preview" are a form submission that renders the preview server-side;
   - review diffs mark changed words with `<ins>` and `<del>`, which browsers distinguish by default.
8. **JavaScript only where a feature needs it.** The architecture is server-rendered, so JavaScript is an enhancement, never a requirement:
   - every page and form works with JavaScript disabled, and tests cover that path;
   - scripts are first-party static files served by the site: no third-party scripts, no inline scripts or event handlers (`script-src 'self'`);
   - no framework and no build step for the prototype: plain ES modules;
   - no tracking or analytics, and no personal data stored in the browser, except the autosaved draft of [ADR 0035](0035-browser-only-drafts.md). A theme preference is not testimony or account data.

   Uses allowed in the prototype: converting displayed instants to the browser's time zone, with UTC in a tooltip ([data model](../specs/data-model.md)), with UTC shown as is when JavaScript is off; copy-to-clipboard in the citation component; a live preview in the editor, with the server-side preview as the fallback; and the draft autosave of ADR 0035. The launch design additionally permits a first-party theme selector. Any other use, a framework or a build step needs a new decision.

## Consequences

- Every page must make sense in the browser's default rendering, which is also the baseline for accessibility (#35) and for the static HTML of editions.
- The launch site adds a stylesheet without changing the testimony contract or requiring CSS for basic HTML comprehension. The CSP permits first-party styles, fonts and the first-party theme script while retaining the prohibition on inline scripts.
- The custodian installs PostgreSQL 17 or later and uv before running the project locally.
- The live design is now specified separately. Revisit item 8 if a feature needs more JavaScript than it allows.
