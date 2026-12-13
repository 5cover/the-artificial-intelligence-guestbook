# 0013. Legal bases, identification-data retention and minors

Status: Accepted (2026-11-18)

Issue: #12, #17

## Context

The privacy notice, the register, the DPIA and the consent texts (#19) all depend on the legal positions taken for the processing. The options and their reasoning are in [legal bases, retention duty and minors](../proposals/legal-bases-and-minors.md), drawing on the [legal research](../research/legal-landscape.md). None of this is legal advice; the review path is [ADR 0007](0007-privacy-review-path.md).

The owner reviewed D1 to D7 on 2026-11-18. Three questions changed the outcome: whether the Guestbook is a hosting provider for decree 2021-1362 (D2), whether a per-country age table could be kept current (D4), and how heavy the explicit-consent statement must be (D6).

## Decision

1. **D1, legal bases.** As in the proposal's table: art. 6(1)(b) for the account (6(1)(f) as fallback), art. 6(1)(a) consent for publication and each optional public field, art. 9(2)(a) explicit consent for sensitive self-disclosure, art. 6(1)(f) or (c) for moderation records, withdrawal evidence and security logs. No reliance on art. 6(1)(e), the art. 17(3)(d) archiving exemption or Loi I&L art. 80.
2. **D2, decree 2021-1362: option C (superseded by [ADR 0021](0021-hosting-identification-data-retention.md)).** No raw IP addresses are collected at submission or kept in proxy logs; anti-abuse uses keyed, rotating hashes. No civil identity is collected. The account email is kept for one year after account closure in a restricted store, used for nothing else and disclosed only to a judicial authority on request.
3. **D3, DSA.** The service is treated as an information society service and a hosting service, and so as an online platform: a notice mechanism (art. 16), statements of reasons (art. 17) and terms describing restrictions (art. 14). This is the same assumption that makes the decree apply under D2; the two positions are taken together.
4. **D4, age threshold: 16 for everyone.** GDPR art. 8(1) lets member states lower the age from 16 but never raise it, so 16 cannot fall below any national threshold and needs no monitoring. No per-country table is kept. There is no minimum age: below 16, the parental path applies.
5. **D5, parental path.** As recommended: an age gate (under 16 or not, no exact age); below 16, a parent's or guardian's email, a magic link, and a confirmation page where the parent states their authority and may read the exact proposed testimony revision; the parent's email deleted once consent is recorded. The first publication must use that exact confirmed revision. If it changes before publication, obtain a new confirmation. The parent's statement also authorizes later moderated revisions of the same testimony for the same purpose: public reading on the website and in downloadable editions. A new link is not needed for every edit. The contributor gives their own publication consent for every submitted revision. A fresh parent confirmation is required before a different use, such as separate promotion. Revisions declared under 16 publish no link, organization, organization type or accompanying note, region, or real-looking display name, and are moderated strictly. Organization type was added on 2026-11-28 because it can reveal a sector of employment even without an organization name. The first release collects no public age range. The gate does not distinguish 16- and 17-year-olds from adults; do not claim that every contributor on the self-consent path is an adult. A contributor who is a minor can withdraw without a parent's approval.
   Re-ask the age band on each submitted correction. The consent path and under-16 publication restrictions for a newly approved revision follow that revision's declaration, not the age band at first publication. A contributor who previously used the parental path may use self-consent on a correction declared at 16 or over. Earlier public revisions and frozen editions are not retroactively changed by the later declaration.
6. **D6, explicit consent: one merged statement.** The explicit consent is part of the publication statement, in a single sentence such as "Publish my testimony in the guestbook, including anything personal it reveals about me", linked to the privacy notice, which names the sensitive categories. The honest-limit statements of the proposal (anonymity towards the public only, legal access, stylometry, mirrors, backups) are shown before submission, with the short stylometry warning for anonymous and pseudonymous contributors.
7. **D7, DPIA.** A DPIA is carried out with the CNIL PIA tool before launch and records these positions and their reasoning.

## Consequences

- The legal drafts (#19) can start: privacy notice, register, DPIA, consent and parental-flow texts.
- Identification-data retention now follows [ADR 0021](0021-hosting-identification-data-retention.md) (#18).
- The data model records the age band against a fixed threshold of 16, with no country, and records the merged statement as both the publication and the explicit consent.
- French 15-year-olds go through the parental path, at the cost of one email to a parent.
- Requests from people who contributed as minors receive prompt handling even though the 16-or-over band does not identify every minor.
- Questions for the pre-launch legal review (ADR 0007): the field-level retention inventory under ADR 0021, whether a free, non-commercial archive is an information society service at all (D2, D3), whether the merged sentence is explicit enough for art. 9(2)(a) (D6), and the proportionality of standing parental authorization (D5). The sources do not establish that this particular archival flow is compliant without review ([CNIL](https://www.cnil.fr/fr/recommandation-4-rechercher-le-consentement-dun-parent-pour-les-mineurs-de-moins-de-15-ans), [EDPB](https://www.edpb.europa.eu/documents/guideline/guidelines-052020-on-consent-under-regulation-2016679_en)).
- Revisit if the project ever takes revenue (which strengthens the information society service reading), if the follow-up to loi 2026-813 on minors and social networks reaches this kind of service, or if the pre-launch review cannot responsibly settle any position.
