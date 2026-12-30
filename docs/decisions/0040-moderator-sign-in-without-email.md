# 0040. Moderators sign in without email

## Context

The back office is behind an SSH tunnel ([ADR 0034](0034-private-back-office-and-action-history.md)), and the SSH key already authenticates the operator to the host. An emailed link would add a dependency on the transactional mail provider: under [ADR 0015](0015-backups-and-transactional-email.md) item 6, a mail outage delays sign-in, which would block moderation, including an urgent quarantine. A link would also need to target a forwarded loopback address.

## Decision

1. A moderator reaches the back office only through the SSH tunnel, and signs in with a moderator account name and a TOTP code, or a passkey. There is no email step and no password. Recovery codes are generated at enrolment and kept in the password manager and the succession envelope.
2. Revisit this decision when a second moderator joins, or after a phishing attempt against the project.

## Consequences

- A transactional mail outage no longer blocks moderation or urgent protective actions.
- Access requires both the SSH key and the TOTP device or passkey; TOTP is still not phishing-resistant, but the back office has no public address at which to phish it.
- Contributors keep magic-link sign-in ([ADR 0003](0003-email-magic-link-auth.md)); moderator accounts are separate from contributor accounts.
