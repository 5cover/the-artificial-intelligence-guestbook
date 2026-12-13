# 0003. Authenticate contributors with email magic links, defended in depth

Status: Accepted (2026-11-15)

Issue: #22

## Context

Authentication exists for anti-abuse and to validate later withdrawal requests, never to provide public identity (plan sections 4, 22, 25). Options considered: email magic links; magic links plus OAuth providers; OAuth only.

OAuth makes mass account creation somewhat harder but excludes people without those accounts, sends login metadata to non-EU companies, adds one maintained integration per provider, and complicates withdrawal if the contributor loses the account. Magic links work for everyone, including parents in a consent flow, and the private email doubles as the contact and withdrawal channel.

The owner raised the risk of spam via temporary email addresses and asked whether to allowlist domains. An allowlist was rejected because it would exclude legitimate ISP, institutional, small and privacy-focused providers, contradicting "anybody can express themselves" ([founding plan: Who can contribute](../plans/main.md#who-can-contribute)). No authentication method stops a determined spammer, so the goal is to make spam unprofitable and cheap to clear.

## Decision

Contributors sign in with single-use, short-lived email magic links. No passwords, no OAuth for now. Defences, in layers:

1. Reconsider disposable-domain blocking and DNS checks only if observed abuse warrants their maintenance and exclusion cost ([ADR 0032](0032-simplify-first-release-and-defer-translations.md)).
2. Nothing auto-publishes ([founding plan: Publication and moderation](../plans/main.md#publication-and-moderation)). Spam can only cost moderator attention, so protect that attention: keep one pending candidate per testimony (a newer edit supersedes the earlier candidate), limit first submissions per day with a manual pause, and give the moderator account restriction, which also refuses the account's pending submission; with one testimony per account, no separate bulk rejection tool is needed.
3. Proof-of-work is deferred under [ADR 0032](0032-simplify-first-release-and-defer-translations.md). Do not use a third-party tracking captcha.
4. Per-account and per-hashed-IP rate limits with short retention.
5. Outbound links in testimonies are marked `rel="ugc nofollow"`, removing the SEO incentive ([founding plan: Anti-abuse](../plans/main.md#anti-abuse)).

The account email is private, never published and never exported to archives.

## Consequences

- Requires a transactional email provider (#10) and DNS authentication (SPF, DKIM, DMARC) on the project domain (#8).
- No blocklist maintenance or proof-of-work challenge is required at launch.
- A contributor who uses a throwaway address loses the ability to authenticate a later withdrawal request; the sign-up page should say so plainly.
- OAuth can be added later by a new ADR if abuse patterns justify it.
