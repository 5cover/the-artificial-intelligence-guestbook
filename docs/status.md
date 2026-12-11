# Project status

## Current phase

The project has an accepted constitution, architecture and product specifications, plus a Django prototype in `app/` that is not yet reproducibly runnable. The prototype is an interpretation to audit, not a source of requirements.

The current phase is the independent specification audit in step 2 of the [design workflow](../AGENTS.md#design-and-delivery-workflow). Documentation consistency corrections are in progress. This does not mean the specifications have passed the audit or that the legal drafts are complete.

## Blockers and unfinished deliverables

- The [decision queue](proposals/README.md#decision-queue) holds the constitutional filter-combination choice reopened by the specification audit, plus any further product or architecture choices found during reconciliation.
- The [legal drafts](README.md#legal-drafts), DPIA and pre-launch review under [ADR 0007](decisions/0007-privacy-review-path.md) are unfinished (#19, #34). Prototype consent placeholders are not approved legal text.
- The prototype still needs a reproducible setup before it can be audited against the settled specifications.

## Next action

Reconcile the remaining contradictory specifications and procedures, keeping the constitutional filter-combination choice in the [decision queue](proposals/README.md#decision-queue) until the owner decides. After the independent specification audit, make the prototype runnable and audit it against the resulting contracts.
