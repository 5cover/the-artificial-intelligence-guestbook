# 0043. Keep transactional messages reviewable in French and English

Status: Accepted (2026-12-19)

Issue: #28, #48

## Context

The [multilingual principles](../constitution/multilingual-principles.md) require French and English throughout the public interface and its notifications, independently of the testimony's language. Some transactional messages explain decisions, deadlines or requests for consent. A single custodian needs to be able to review both versions and compare the wording with the governing rules.

The prototype embeds subjects and bodies in Python send helpers across accounts, testimonies, moderation and reports. Some messages are assembled from separate fragments. Marking those strings for translation does not give the custodian a way to review each complete message in both languages without following its Python code. The helpers also do not explicitly select the recipient's locale, which matters when a moderator triggers a send or a background job runs it. Do not retain that organization as the implementation baseline.

## Decision

1. Give each user-facing transactional message a stable name and one authoritative source for its subject and body. Both language versions, including conditional wording, must be findable and reviewable as complete messages without tracing send code. Calling code selects the message and supplies its facts, such as a deadline, reason or link; it does not assemble user-facing prose.
2. Select the recipient's interface locale explicitly for each send. Use the account's [interface locale](../specs/data-model/Account.md) when sending to an account holder, including from background jobs. Do not derive it from the testimony language, the moderator's interface or the job's ambient locale. A flow that writes to someone without an account must define how their locale is selected.
3. Keep public interface localization separate from testimony content. The localized interface follows the [URL specification](../specs/identifiers.md#urls) and does not change original text, its language metadata or permanent citation URLs.

## Consequences

- The custodian can review whole French and English messages against the same rules without reading the delivery logic or hunting across domain apps.
- #28 still chooses the website's localization mechanism and how to arrange or preview message sources. This ADR does not require a separate mail service, template engine or translation system. It changes neither when messages are sent nor the delivery and retry behavior required by other specifications.
