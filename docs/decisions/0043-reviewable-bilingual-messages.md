# 0043. Keep transactional messages reviewable in French and English

Status: Accepted (2026-12-19)

Issue: #28, #48

## Context

The [multilingual principles](../constitution/multilingual-principles.md) require French and English throughout the public interface and its notifications, independently of the testimony's language. Some transactional messages explain decisions, deadlines or requests for consent. A single custodian needs to be able to review both versions and compare the wording with the governing rules.

The prototype embeds subjects and bodies in Python send helpers across accounts, testimonies, moderation and reports. Some messages are assembled from separate fragments. Marking those strings for translation does not give the custodian a way to review each complete message in both languages without following its Python code. The helpers also do not explicitly select the recipient's locale, which matters when a moderator triggers a send or a background job runs it. Do not retain that organization as the implementation baseline.

## Decision

1. Give each user-facing transactional message a stable name. Keep the complete French and English subjects and bodies together by message name as plain-text Django templates. These templates are the authoritative copy, including conditional wording. Calling code selects the message and supplies its facts, such as a deadline, reason or link; it does not assemble user-facing prose.
2. Select the locale explicitly for each send, including background jobs. For account mail, use the account's [saved interface locale](../specs/data-model/Account.md). If a person acts without an account, use the language of that form for mail about the action, retaining that locale with the relevant record when later replies are expected. A parental confirmation request uses the signed-in contributor's account locale. The link opens that language, and the parent can switch languages on the confirmation page. The receipt uses the language in which the parent confirms. Send one language per email rather than adding every supported language to each message. Never use the testimony language, the moderator's interface or the job's ambient locale as a proxy for the recipient's language.
3. Use Django's built-in gettext catalogs and `LocaleMiddleware` for the public interface, with `i18n_patterns()` giving both English and French an explicit `/en/` or `/fr/` prefix. A localized URL sets the language of that page. Neutral public URLs keep the behavior in the [URL specification](../specs/identifiers.md#urls); where a neutral URL negotiates the interface language, use the browser's `Accept-Language` header and fall back to English if neither supported language matches. Localization does not change testimony text, its language metadata or permanent citation URLs.

## Consequences

- The custodian can review whole French and English messages against the same rules without reading the delivery logic or hunting across domain apps.
- #28 implements localization with the existing Django stack. Review the paired mail templates directly; no separate preview system, mail service, template engine or translation platform is required. This decision changes neither when messages are sent nor the delivery and retry behavior required by other specifications.
