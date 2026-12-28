# Decisions awaiting owner review

- Use `mdlint` for Markdown and offline local links, and `jsonvet` for JSON formatting, both locked and run through uv. This removes the pnpm and Node toolchain. The existing JSON schemas need no formatting changes. The rejected `mdrefcheck` treated citation text as broken links, and `json-lint-tools` interpreted noninteractive input as stdin instead of checking the named files. `mdlint` does not enforce the custom unnumbered-heading rule, and its bare-URL rule reports false positives on existing links, so these two conventions require review. This touches `pyproject.toml`, `uv.lock`, the documentation workflow, and development guidance.

## Framework research experiment scope

- Compare the requested Ash withdrawal-confirmation spike with a Django/Python control using the existing project environment. This tests the accepted stack against Ash directly and limits setup; a TypeScript control remains a useful separate comparison.
- Keep synthetic experiment code and locally installed tooling under `ignore/`, and record setup, results and reproducibility limits in the RFP. This keeps the committed changes research-only while allowing real checks. Do not treat either spike as production implementation.
- Investigate Causeway's support and invocation boundary from primary sources, then attempt a small headless enforcement spike in `ignore/` despite the unverified support term. The spike can distinguish documented behavior from observed behavior without treating a release as supported or selecting it for production.
- Extend the comparison with first-publication parental and moderation ordering, stale candidates and a hold, alongside withdrawal confirmation, using each ecosystem's reasonable idioms. Add a small strict TypeScript domain-only control without implying a full TypeScript stack has been tested. Record per-criterion estimates for Ash and Causeway with confidence and gate caveats, rather than treating missing proof as either a pass or a failure.

These are choices about the research, not changes to the specification, stack decision or unresolved recovery and verification policies. Touched: the stack RFP, disposable `ignore/` experiments and this queue.
