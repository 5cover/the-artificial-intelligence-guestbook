# 0023. Assign sequential public testimony IDs at first publication

Status: Accepted (2026-11-30)

Issue: #15, #24

## Context

Published testimonies are already discoverable through the public index. Random public IDs do not protect unpublished material, and tolerant decoding adds aliases to permanent URLs.

## Decision

Allocate positive decimal IDs in a single sequence at first publication. Gaps are allowed, but IDs never change or get reused, even after withdrawal. Use exact canonical spelling, without input normalization. Keep the public ID separate from the internal ID.

Authors manage their testimony at the authenticated account route without an ID in the URL. Staff review uses the existing keyed digest of the internal ID as a locator, with authorization on every request. Neither the public ID nor the staff handle grants access. See the [identifier specification](../specs/identifiers.md).

## Consequences

IDs reveal allocation order, not the number of drafts or submissions. The archive serializes IDs as strings. Withdrawal codes and sign-in links remain unguessable credentials; this decision does not change them. The prototype's random public IDs are a known difference to address after the specification audit.
