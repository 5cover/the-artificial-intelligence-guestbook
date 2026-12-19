# 0009. Testimonies are licensed CC BY 4.0, separately from the project's own intellectual property

Status: Accepted (2026-11-15)

Issue: #11

## Context

Contributors own the copyright (droit d'auteur) in what they write, and French moral rights cannot be transferred. To publish, translate, redact and redistribute testimonies in editions and mirrors, the project needs permission from each contributor. The [legal research](../research/legal-landscape.md), sections 10 and 11, found that:

- a written, scoped grant is advisable under French copyright formalism;
- CC BY 4.0 cannot be revoked for people who already received the work, so licence and GDPR withdrawal operate on different axes;
- fully AI-generated text may not be protected by copyright at all.

CC BY 4.0 permits third-party mirrors while keeping the contributor's copyright and chosen attribution intact. The project's other material needs a separate licence decision.

## Decision

1. **Contributors keep their copyright.** Nothing is assigned to the project.
2. **Public licence.** On publication, each testimony's text is licensed by its contributor under Creative Commons Attribution 4.0 International (CC BY 4.0). Attribution follows the contributor's chosen public identity: real name, pseudonym, or "Anonymous". Public metadata published with a testimony is released under the same licence.
3. **Project grant.** At submission, the contributor also grants the project a non-exclusive, free, worldwide permission covering what the project itself must be able to do: store and moderate the submission; publish, index and display it; produce and display labelled translations; remove or purge copies for moderation or privacy reasons without rewriting the contributor's text; include it in archival editions and deposit those editions with archival institutions. The contributor declares that the text is theirs to license (or that AI involvement is disclosed), and that publishing it does not infringe someone else's rights. The project is never obliged to publish a submission.
4. **Withdrawal is separate from the licence.** Withdrawal is a privacy right handled by the [deletion lifecycle](../constitution/deletion-philosophy.md). The submission message explains that copies others have obtained cannot be recalled. The linked legal texts explain that withdrawal removes the testimony from everything the project controls but cannot revoke the CC BY licence for those copies ([ADR 0013](0013-legal-bases-and-minors.md), D6).
5. **Separation from the project's own IP.** The contributor's CC BY grant covers testimonies and their public metadata only. It does not license the project's code, website design, name, logo, documentation or context material. Those materials are governed by [ADR 0016](0016-project-licensing.md). Testimonies are never stored in the source repository. Editions carry a licence file that states which licence covers which part.

## Consequences

- Grant and licence texts must be drafted in French and English (#19). They will be clearer for being short.
- Each testimony's licence and attribution string are stored with it and exported in editions.
- Translations, project-authored material, website design and the edition compilation are licensed separately by [ADR 0016](0016-project-licensing.md).
