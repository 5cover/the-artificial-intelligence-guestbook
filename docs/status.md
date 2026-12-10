# Project status

## Current phase

The project has an accepted constitution, architecture and product specifications, plus a Django prototype in `app/` that is not yet reproducibly runnable. The prototype is an interpretation to audit, not a source of requirements.

The current phase is the independent specification audit in step 2 of the [design workflow](../AGENTS.md#design-and-delivery-workflow). Documentation consistency corrections are in progress. This does not mean the specifications have passed the audit or that the legal drafts are complete.

## Blockers and unfinished deliverables

- The [decision queue](proposals/README.md#decision-queue) holds any product or architecture choices reopened by the specification audit.
- The [legal drafts](README.md#legal-drafts), DPIA and pre-launch review under [ADR 0007](decisions/0007-privacy-review-path.md) are unfinished (#19, #34). Prototype consent placeholders are not approved legal text.
- The prototype still needs a reproducible setup before it can be audited against the settled specifications.

## Next action

Replace remaining prose citations to removed section numbers with checked heading links, then reconcile contradictory specifications and procedures. Keep decisions requiring a new policy choice in the decision queue. After the independent specification audit, make the prototype runnable and audit it against the resulting contracts.
