# 0015. Backups at Hetzner Object Storage, transactional email through Scaleway TEM

Issue: #10, #31

## Context

The server is an OVHcloud VPS-1 ([ADR 0014](0014-provisional-vps-ovhcloud.md)). Backups must be encrypted before they leave it, held at a different provider with separate credentials, and append-only or object-locked for the retention window ([threat model](../specs/threat-model.md#backups-and-editions); [ADR 0002](0002-single-eu-vps.md)). The site must send magic links (ADR 0003), parental-consent links and notices; the project mailbox is limited to 200 emails per hour and is not meant for this. Options and sources are in the [backup design](../proposals/infrastructure.md#backup-design) and [email comparison](../proposals/infrastructure.md#email-comparison-and-recommendation).

## Decision

1. **Backups:** daily PostgreSQL dumps, encrypted on the VPS with age to a public recipient only, uploaded to a Hetzner Object Storage bucket in Helsinki or Nuremberg (not Falkenstein), with object lock in compliance mode. The private key is held offline.
2. **Transactional email:** Scaleway Transactional Email (TEM), over SMTP or its API, with SPF and DKIM on `theaiguestbook.org`. No open or click tracking and no link rewriting.

3. **Retention window:** 30 days, equal to the object-lock retention. Backups older than 30 days are deleted, and the privacy notice publishes the window. The encrypted off-server erase-on-restore journal stays required: a restore brings back data erased after the backup was taken unless the independently recovered log is reconciled ([deletion lifecycle](../specs/deletion-lifecycle.md#backups)).
4. **Key custody:** the age private key is kept offline by the custodian and as a paper copy stored apart from the custodian's computer; the succession envelope (#33) says where. No second person is required.
5. **Recovery point:** daily dumps only, no WAL archiving. When daily dumps succeed, the target is up to a day of data loss; an older or unusable backup can mean more loss. Identification evidence created after the last backup may also be lost; acceptance of that risk under applicable retention obligations requires pre-launch legal review.
6. **No standby mail provider for now.** If Scaleway TEM is unavailable, sign-in and notices are delayed until it returns.
7. **Verification first:** test accounts are created at Hetzner and Scaleway to prove object lock and the absence of tracking before production use.

## Consequences

- Three providers, three accounts: OVHcloud (domain, DNS, mailbox, server), Hetzner (backups), Scaleway (mail). A lock at OVHcloud does not reach the backups or the mail account.
- Both providers need a DPA on file and an entry in the processing register (#19), and their credentials and two-factor setups go in the succession envelope (#33).
- DMARC can be tightened only once Scaleway TEM passes SPF and DKIM alignment ([mailbox procedure](../procedures/project-mailbox-and-dmarc.md#tightening-the-policy)).
- Expected cost: about EUR 11 per month excluding VAT with the VPS ([infrastructure proposal](../proposals/infrastructure.md)).
