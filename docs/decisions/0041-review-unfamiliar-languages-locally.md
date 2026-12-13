# 0041. Review unfamiliar languages with local machine translation

Status: Accepted (2026-12-13)

## Context

The mission accepts testimonies from anybody in any language, and the custodian reads French and English. [ADR 0032](0032-simplify-first-release-and-defer-translations.md) said an original the custodian cannot assess "remains private and receives an honest response", but the lifecycle had no outcome for it, and refusal must cite a publishing rule that does not exist for an unfamiliar language. Refusing languages the custodian does not read would contradict the constitution.

Online translation services are excluded: the threat model forbids sending unpublished testimonies to external services. Without a processor agreement, sending them is a disclosure to a third party whatever the provider stores. Google Cloud Translation offers contractual terms but states that "data cannot be configured to remain in a specific region for processing" ([Cloud Translation data usage](https://docs.cloud.google.com/translate/data-usage), fetched 2026-12-13), which conflicts with EU processing (privacy assumption 11). Local tools avoid the question. Firefox's built-in page translation uses Mozilla's MPL-2.0 Bergamot engine in the browser, and Mozilla's model registry lists Chinese among other languages. Argos Translate (MIT) and open-weight models such as Qwen3 (Apache-2.0) run offline. Their translation quality for moderation was not tested.

## Decision

1. Not reading a language is never a reason to refuse a testimony.
2. The custodian reviews a language they cannot read with local machine translation on their own machine, outside the application. First choice is the browser's built-in page translation of the back-office page, which copies the text into no other program; fallbacks are Argos Translate or a local open-weight model. Online translation services are never used for unpublished content. The [moderation procedure](../procedures/moderate-testimonies.md#reviewing-a-language-you-cannot-read) describes the tools and a check that translation really is local.
3. When an original still cannot be assessed safely, because no available tool translates it or the translation is too unreliable to apply the rules, the custodian closes the candidate with the `unreviewable` decision. It is not a sanction, cites no publishing rule, explains the reason honestly, suggests resubmitting with the contributor's own French or English version in the text, and falls under the deferred-effect rule of [ADR 0038](0038-defer-irreversible-moderation-effects.md).
4. This amends ADR 0032's sentence on originals the custodian cannot assess.

## Consequences

- Machine translation informs a moderation judgment but is never stored, shown or published, consistent with multilingual principle 6.
- The illegal-content protocol permits in-place local browser translation, the only aid that copies nothing, for flagged items.
- Mozilla's statement that its translation runs locally could not be retrieved; the procedure's offline check replaces trust in it.
- Revisit when hosted testimony translations are reconsidered ([roadmap](../roadmap.md#deferred-capabilities)).
