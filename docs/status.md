# Project status

## Current phase

The project has an accepted constitution, architecture and product specifications, plus a Django prototype in `app/` that is not yet reproducibly runnable. The prototype is an interpretation to audit, not a source of requirements.

The current phase is the independent specification audit in step 2 of the [design workflow](../AGENTS.md#design-and-delivery-workflow). The accepted simplifications, edition/privacy corrections and private back-office contract are recorded in [ADRs 0032-0034](decisions/0032-simplify-first-release-and-defer-translations.md) and the [delivery roadmap](roadmap.md). This does not mean the specifications have passed the audit or that the legal drafts are complete.

The [decision queue](proposals/README.md#decision-queue) has no outstanding product or architecture decisions.

## Blockers and unfinished deliverables

- The [legal drafts](README.md#legal-drafts), DPIA and pre-launch review under [ADR 0007](decisions/0007-privacy-review-path.md) are unfinished (#19, #34). Prototype consent placeholders are not approved legal text.
- The prototype still needs a reproducible setup before it can be audited against the settled specifications.

## Next action

Finish the independent specification audit and resolve any remaining conflicts. Then make the prototype runnable and audit it against the resulting contracts.
