# 0029. Review public edits and let contributors hide independently

Status: Accepted (2026-12-10)

Issue: #24

## Context

An edit can expose a secret or replace a whole testimony. Edit size cannot distinguish safe changes. Contributors still need to take unsafe text down without waiting for review.

## Decision

Approve all edits before publishing them. Let contributors hide a previously published testimony immediately, either until they explicitly show it or until their correction is approved. Approval can clear only the latter setting, atomically with installing the approved revision. Contributor hiding, moderation and legal holds are independent.

Use one public eligibility rule for live output and new editions. Hiding does not change editions already published. Retain revision bodies only for an active use or a preservation obligation, and notify affected users by email for every moderation decision where lawful and a contact channel exists.

Define the rule in the domain and enforce it for PostgreSQL public reads through a filtered view and a restricted read role, as specified in the [public read boundary](../specs/data-model.md#36-public-read-boundary). Public reads cannot bypass the view to read private tables. Cache invalidation and generated-file handling remain separate obligations; a computed column is not an access boundary.

## Consequences

The [testimony model](../specs/data-model/Testimony.md) defines visibility and the [revision model](../specs/data-model/Revision.md) defines retention and access. Exact screen layout remains for frontend design. The prototype is unchanged.
