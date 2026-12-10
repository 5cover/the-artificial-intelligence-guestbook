# 0025. TOTP for moderators, and destructive actions recorded where they happen

Status: Accepted (2026-12-01)

Issue: #20, #34

## Context

The [threat model](../specs/threat-model.md#administration), required a phishing-resistant second factor (WebAuthn or passkey) for administration, and an append-only audit log of destructive actions. Moderators sign in by magic link only, and no audit log exists.

The threat that the second factor addresses is takeover of the moderator's mailbox, which would yield a magic link. Any second factor that does not depend on the mailbox defeats it. Phishing resistance adds protection against a real-time relay of a code through a look-alike site. At launch the owner is the only moderator, knows the domain and signs in directly, so that residual risk is small. TOTP is a habit the owner already has, while passkeys depend on an authenticator on each device used.

A separate audit log would mostly duplicate the moderation records, and an append-only record of deletions would keep traces of withdrawn testimonies that the deletion lifecycle requires to disappear. Reviewing section 3.2's list of destructive actions against existing records found two gaps in ModerationRecord, and one untracked path, direct edits in the admin.

## Decision

1. Moderators sign in with a magic link and a TOTP code. Passkeys are accepted as an alternative but not required. Recovery codes are generated at enrolment and kept in the password manager and the succession envelope. The TOTP secret is held by the authentication library, outside the domain model.
2. Keeping the moderation area off the public internet, reached through an SSH tunnel or WireGuard, stays strongly recommended. It also makes a phished code or a stolen mailbox useless on its own.
3. Revisit item 1 when a second moderator joins, or after any phishing attempt against the project.
4. There is no separate audit log. Every destructive action goes through a path that leaves its own record:
   1. moderation decisions in ModerationRecord;
   2. withdrawals and closures in their withdrawal request records;
   3. scheduled purges in the job's output, which reports counts, not the identity of what was deleted;
   4. restores in the restore procedure's report.
5. ModerationRecord gains a `lift-restriction` decision, which ends an account restriction, and an optional `account` reference, required for `restrict-account` and `lift-restriction`.
6. The Django admin is read-only for domain tables. Changes to testimonies, revisions, accounts, consents, reports, notices and moderation records go through the recorded paths of item 4.

## Consequences

Moderator sign-in needs a TOTP app and an enrolment step, and loses protection against a real-time phishing relay, which the private network of item 2 mostly restores. Accountability for destructive actions rests on records that already exist and follow their own retention, so it ends when they are deleted under the retention schedule. Any new destructive action needs a recorded path before it is built. The prototype has none of this: no second factor, a writable admin, and no `lift-restriction` or `account` reference ([ADR 0018](0018-implementation-choices-of-the-mvp.md), "Revisions and review").
