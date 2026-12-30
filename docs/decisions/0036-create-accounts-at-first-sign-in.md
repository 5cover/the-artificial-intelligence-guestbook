# 0036. Create accounts at the first successful sign-in

## Context

An account created on request would let anyone make the service store an arbitrary person's address, and an unused account would have no starting event for its retention clock. The specifications must also say whether deleting an account that never submitted anything sends its address to the restricted store of [ADR 0021](0021-hosting-identification-data-retention.md), or whether a contributor can change their address.

## Decision

1. An account is created by its first successful magic-link sign-in. Before that, the address exists only in the sign-in token, which is deleted within 24 hours. No account, verification flag or other record is created by a request.
2. When an account that never submitted anything is deleted under the retention schedule, nothing is kept in the restricted identification store. An account that never contributed content is treated as outside Decree 2021-1362, which concerns those who contributed to creating content. This is a working assumption for the [legal review](0007-privacy-review-path.md).
3. The account email cannot be changed in the first release. A contributor who loses access to their mailbox uses the general privacy request path, like any other request needing proportionate verification.

## Consequences

- Accounts need no verification timestamp; each has a last sign-in from which the inactivity clock runs.
- A sign-in request for someone else's address leaves nothing beyond the short-lived token.
- Losing a mailbox makes self-service withdrawal impossible; the privacy notice and the account page say so, as ADR 0003 already requires for throwaway addresses.
- Revisit item 3 when repeated requests make the manual path a bottleneck ([roadmap](../roadmap.md#deferred-capabilities)), and item 2 if the legal review reads the decree differently.
