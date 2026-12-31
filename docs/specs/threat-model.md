# Threat model

Issue: #20

Basis: plan sections 21, 25, 26, 30; [ADR 0002](../decisions/0002-single-eu-vps.md), [ADR 0003](../decisions/0003-email-magic-link-auth.md), [ADR 0006](../decisions/0006-archive-first-replaceable-application.md); [privacy assumptions](../constitution/privacy-assumptions.md).

Stack-independent. Controls marked **(required)** are launch requirements; the rest are recommended.

## Assets

Asset|Why it matters|Where it lives
-|-|-
Unpublished testimonies|Potentially sensitive self-disclosure not yet consented to publication; may contain third-party data or secrets awaiting moderation|Database, backups
Account emails|The only link between a person and their testimonies; enables withdrawal and could de-anonymize anonymous testimonies|Database, backups, email provider logs
Moderation records, text awaiting review|Contain exactly what was judged unfit to publish|Database, backups
Privacy and withdrawal requests|Reveal who asked for what|Database, mailbox, backups
Admin access|Full control over all of the above|App, VPS
Custodian accounts|Email, registrar, VPS provider, backup provider, GitHub, DNS. Each one can take over the project|External providers
Backup encryption keys and edition signing keys|Confidentiality of backups; authenticity of editions|Offline, escrow
Journal decryption key|Confidentiality of recovery metadata|Application server; independent recovery copy separately from the server
Published archive and editions|Integrity and availability; the project's purpose|Database, static files, mirrors
The domain|Every permanent URL depends on it|Registrar, DNS

## Adversaries

1. Spammers and SEO abusers: automated, high volume, low sophistication.
2. Harassers and doxxers: use testimonies to target third parties, or try to unmask anonymous contributors.
3. Opportunistic attackers: credential stuffing, scanning for known vulnerabilities, compromised dependencies.
4. Targeted attackers: someone seeking the identity behind a specific anonymous testimony, or wanting to deface or delete the archive.
5. Ideological flooders: try to overwhelm moderation or skew the archive.
6. Insider error: the custodian making a destructive mistake, or an export leaking private fields.
7. Providers and legal process: hosting, email or backup providers, and legal requests for data.

## Threats and controls

### Authentication and accounts

- **Magic-link token theft or replay.** Apply the [sign-in token controls](data-model/SignInToken.md) **(required)**.
- **Email security scanners consuming links.** Corporate mail filters often prefetch links, which would burn single-use tokens or log in the scanner. Opening the link shows a confirmation page, and login happens only on an explicit POST from that page **(required)**. Offering a short one-time code as an alternative to the link is recommended.
- **Parental confirmation link theft.** Apply the [parental confirmation link controls](../decisions/0042-parallel-parental-confirmation.md) **(required)**. Anyone who obtains the email within the request's validity period could read the minor's unpublished text and confirm; whoever controls that mailbox controls the consent anyway.
- **Irreversible actions from a borrowed or stolen session.** Apply the [request verification rules](deletion-lifecycle.md#requests), including the distinction between irreversible actions and hiding **(required)**.
- **Account enumeration.** The sign-in form responds identically whether or not an account exists **(required)**.
- **Session hijacking.** Secure, HttpOnly, SameSite cookies; session rotation at login; CSRF protection on every state-changing request; HTTPS only with HSTS **(required)**.
- **Mass reporting.** Report counts never act as a vote and never edit, hide or remove a testimony. Urgent reports alert the custodian for manual triage ([reports](reports.md)).
- **Disposable and mass accounts.** See ADR 0003: email verification, rate limits and one pending candidate per testimony. Revisit additional challenges only for observed abuse.

### Administration

- **Admin takeover through the custodian's mailbox.** Moderator sign-in does not use email at all: it requires the SSH tunnel and a TOTP code with recovery codes, or a passkey ([ADR 0040](../decisions/0040-moderator-sign-in-without-email.md)) **(required)**. TOTP is not phishing-resistant; this is accepted while the only moderator is the owner, who reaches the back office only through an SSH tunnel, and is revisited when a second moderator joins ([ADR 0025](../decisions/0025-moderator-totp-and-recorded-destructive-actions.md)).
- **Exposed admin surface.** The back office is not reachable from the public internet: it listens only on the production host's loopback interface and is reached through an SSH tunnel ([ADR 0034](../decisions/0034-private-back-office-and-action-history.md); [back office](back-office.md#access-and-orientation)) **(required)**.
- **Destructive mistakes.** Destructive actions (refusal, removal, purge) require confirmation and go only through paths that leave their own record: moderation records, withdrawal request records, purge job output and restore reports. The Django admin is read-only for domain tables. There is no separate audit log, because one would keep traces of erased testimonies ([ADR 0025](../decisions/0025-moderator-totp-and-recorded-destructive-actions.md)). Deletion is recoverable from backups until the backup expiry window passes, which is consistent with the deletion lifecycle.

### Content

- **Stored XSS through testimonies.** Apply the [testimony text format and rendering controls](data-model/Testimony.md#text-format) **(required)**. No user-supplied HTML is ever rendered **(required)**. A strict Content-Security-Policy with no inline scripts **(required)**.
- **Link abuse and SEO spam.** Outbound links carry `rel="ugc nofollow noopener"` **(required)**. The review view shows the target of every link in the candidate.
- **Unicode abuse.** Text is normalized to NFC. Bidirectional control characters and combining marks are not stripped, because legitimate right-to-left text must survive; the review view shows bidirectional control characters visibly, so they cannot disguise text from the moderator.
- **Secrets and credentials in testimonies.** The moderator reads every submission and edit before publication. There is no automated content flagging in the first release: the obvious local library, detect-secrets, had no release after May 2024 (1.5.0, [PyPI](https://pypi.org/project/detect-secrets/), checked 2026-12-13). A maintained local library may later add signals, never replace reading ([roadmap](../roadmap.md#deferred-capabilities)). Secrets found are purged ([moderation procedure](../procedures/moderate-testimonies.md#a-testimony-contains-a-secret)).
- **Third-party personal data and doxxing.** Handled by moderation (constitution), which reads every submission.
- **Re-identification of anonymous and pseudonymous contributors.** No public account linkage; identity fields are optional and empty by default. Explain the limits of anonymity and review the combination of testimony text and public metadata before release ([browsing and filters](browsing-and-filters.md#where-privacy-is-decided)). No timestamps finer than the date on public pages, no date at all on tombstones, and no public age for anyone ([PublicIdentity](data-model/PublicIdentity.md)). Exports apply the same rules.
- **Identification by writing style.** Stylometry, increasingly assisted by language models, can attribute anonymous text to known authors ([privacy research](../research/privacy-failures.md), lesson 3). No technical control prevents it. The legal texts linked from the submission message explain this limit of anonymity ([ADR 0013](../decisions/0013-legal-bases-and-minors.md), D6). The archive offers no "similar testimonies" or style statistics that would make it easier.

### Availability and abuse at scale

- **Flooding the moderation queue.** One testimony per account with one pending candidate, a configurable daily limit on first submissions, a manual switch that pauses first submissions, and account restriction, which also refuses the account's pending candidate (ADR 0003).
- **Denial of service.** No shared cache serves testimony pages, data responses or edition packages, so each request is answered from current state ([ADR 0044](../decisions/0044-no-shared-cache-and-per-request-downloads.md)). Dynamic endpoints are rate-limited per hashed IP. A CDN would add a processor and usually a non-EU one, so none by default. If traffic or attacks justify one, prefer an EU provider and record it as an ADR, with a verified purge that fails closed.

### Server and supply chain

- **Server compromise.** SSH keys only, no root login, minimal open ports, automatic security updates, services running as unprivileged users, secrets outside the repository and readable only by the app user **(required)**.
- **Compromised dependency.** Minimal dependency count is a stack selection criterion. Lockfiles committed, automated update PRs, updates applied on a fixed cadence and immediately for security advisories.
- **Known vulnerabilities in the stack.** A supported framework version at all times; end-of-support dates go on the operations calendar.

### Data leaving the system

- **Export leakage of private fields.** Apply the [field policies and output checks](data-model.md#field-policies) **(required)**.
- **Logs.** Application logs record named events with fixed fields, never domain objects, request bodies, headers, or exceptions with local variables. Logs never contain testimony text, emails, tokens or IP addresses in any form. The reverse-proxy access log records paths without query strings and no referrer, and no IP address. Keyed rate-limit hashes stay in rate-limit state, not in logs. The pre-launch review checks the actual logs with planted canary values. Reverse-proxy logs have short retention. Retention may be constrained by law (legal research, section 6); the final values go in the retention schedule (#18).
- **Unpublished content sent to third parties.** Unpublished testimonies are never sent to external services, including machine translation or AI tools **(required)**. Machine translation running locally on the custodian's own machine is not an external service and may inform review ([ADR 0041](../decisions/0041-review-unfamiliar-languages-locally.md)). Hosted testimony translations are out of scope for the first release.
- **Provider access and legal requests.** EU-controlled processors with DPAs. A documented procedure for answering legal requests, including the right to challenge them and to inform the contributor where lawful. Contributors are told before submitting that confidentiality holds only to the extent French and EU law allow: lawful requests can reach the account email the project holds. In the Belfast Project, oral-history confidentiality promises were overridden by subpoenas ([archive-failures research](../research/archive-failures.md)).
- **Identity documents arriving by email.** People sometimes send identity documents unasked, for example with a withdrawal request. They are never requested by default, and are deleted on receipt under the request record ([deletion lifecycle](deletion-lifecycle.md#requests)).
- **Suspected illegal content held by the project.** An [active legal hold](data-model/Testimony.md#active-legal-hold-operational) quarantines the content without deleting it or changing its lifecycle state. It keeps text out of the moderation interface by default and follows the [illegal-content protocol](../operations/illegal-content.md).

### Backups and editions

- **Backup theft.** Backups are encrypted client-side before leaving the VPS **(required)**. Keys are held offline and in succession escrow.
- **Journal exposure on server compromise.** The server holds a separate journal decryption key for runtime writers. An attacker compromising it can obtain that key and decrypt journal metadata accessible to the server. An independent recovery copy is kept separately from the server; the backup decryption key remains offline ([ADR 0022](../decisions/0022-restore-journal-and-closed-case-deletion.md)).
- **Incomplete recovery log.** Storage and operational evidence can support a currency check, but cannot prove that every silently omitted later record is present. A known missing, unreadable or incomplete log blocks affected recovery and reopening when safe public operation cannot be established. Simultaneous loss of independent copies and unknown provider omissions remain accepted risks ([deletion lifecycle](deletion-lifecycle.md#backups)).
- **Ransomware or account compromise deleting backups.** The backup target is append-only or object-locked for the retention window, and held at a different provider with separate credentials **(required)**.
- **Forged or tampered editions.** Editions ship with checksums (BagIt manifests) and a detached signature. The public key is published on the site, in the repository and in each edition. Key rotation and succession are documented.

### Custodian accounts and domain

- **Takeover of email, registrar, VPS, DNS, GitHub or backup accounts.** Use hardware-key two-factor authentication for provider and code-hosting accounts where it is supported. TOTP is the accepted fallback for the OVHcloud account ([ADR 0008](../decisions/0008-canonical-domain.md); [ADR 0014](../decisions/0014-provisional-vps-ovhcloud.md)). The project mailbox currently has no second factor and is not an administrator login; its unique password and encrypted client device limit exposure, while moderator access has its own second factor ([ADR 0025](../decisions/0025-moderator-totp-and-recorded-destructive-actions.md)). Keep recovery codes in escrow **(required)**.
- **Domain hijack or lapse.** Registrar lock, DNSSEC, auto-renew, a registration extended to at least 5 years at launch, expiry monitoring, and a registrar separate from the VPS host ([ADR 0008](../decisions/0008-canonical-domain.md)).
- **Domain or account suspension after unanswered abuse reports.** A registrar or host may suspend a service whose abuse reports go unanswered; this happened to a Mastodon instance ([moderation research](../research/moderation-failures.md)). The registrar and host notification mailboxes are read daily, and abuse reports are answered within 24 hours ([recurring duties](../operations/recurring-duties.md)).
- **Lockout of a provider account.** Providers have locked accounts after abuse reports, with disputed warnings ([infrastructure proposal](../proposals/infrastructure.md#failure-cases-and-their-lessons)). The domain and VPS currently share OVHcloud, while backups and transactional mail use separate providers. That concentration can interrupt the live service, but a lockout does not remove the off-site archive copy. The recovery path keeps separate credentials and never depends on recovering the OVHcloud account first.
- **Email spoofing of the project.** SPF, DKIM and DMARC on the canonical domain. If defensive domains are registered later, park them with `p=reject`; none are registered under [ADR 0008](../decisions/0008-canonical-domain.md).

### Structural controls

The absence of comments, messaging, profiles and follower graphs ([founding plan: No social network](../plans/main.md#no-social-network)) is itself a security control. It removes the main channels for harassment, grooming and social engineering between users, including towards minors. New social features must be threat-modelled before they are proposed.

## Vulnerability disclosure

Before launch, the repository has a `SECURITY.md` with a private reporting channel (GitHub private vulnerability reporting plus an email address). Security issues are not discussed in public issues until they are fixed ([ADR 0005](../decisions/0005-public-tracking.md)).

## Residual risks accepted for the MVP

- A single VPS is a single point of failure. Recovery relies on tested backups.
- A determined, well-resourced spammer can still create accounts. Moderation is the final barrier, and its capacity is the binding constraint.
- Copies of editions downloaded by third parties cannot be recalled (deletion philosophy).
- The custodian is a single person. Their account security is the project's security.
