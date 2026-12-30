---
name: legal-texts-current
description: Current legal texts are presented without application review flags or stored version labels.
---

The application presents the current legal texts without a runtime legal-review flag or hardcoded text-version strings. Consent remains associated with the submitted revision, its time and language.

Why: the owner said, "The implementation should treat the legal texts as already reviewed instead of inventing new conditionals" and "The texts are the current version and that's it. There will never be two competing version of the legal texts in the repository."

How to apply: do not introduce runtime review switches or per-consent legal text versions for the current texts. Keep the actual legal review and publication work separate from application configuration.
