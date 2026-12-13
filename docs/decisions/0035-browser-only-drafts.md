# 0035. Keep unsubmitted drafts in the contributor's browser only

Status: Accepted (2026-12-13)

## Context

The testimony model had a `draft` state and a 90-day retention rule for drafts, with a reminder email, but no object held a draft's text. Server-side drafts would store unconsented, possibly sensitive text before any publication consent exists, and would add an expiry job, a reminder flow and a retention row. Losing a long text to a reload, a crash or the round trip to the sign-in email is still a real cost for contributors.

The project never receives a copy that stays in the browser, so such a copy is not data the project collects or holds. Storing it on the device is still storage on the terminal under the French cookie rules (Loi Informatique et Libertés art. 82). The CNIL exempts storage strictly necessary for a service the user explicitly requested, and gives the contents of a shopping cart as an example ([CNIL, "Que dit la loi ?"](https://www.cnil.fr/fr/cookies-et-autres-traceurs/regles/cookies/que-dit-la-loi), fetched 2026-12-13). The CNIL's wording covers any storage on the terminal; that it covers `localStorage` is an inference.

## Decision

1. The server stores no draft. A testimony exists from its first submission; there is no `draft` state. Since submitted text stays private until review and can be edited or cancelled, submitting is how a contributor saves.
2. With JavaScript, the writing form autosaves its fields in the browser's `localStorage`. The copy is never sent to the server except by submitting. It is deleted on successful submission and expires 7 days after its last change, checked when the form loads. The form says that the text is saved on this device only and offers a button to discard it. Without JavaScript the form works without autosave.
3. A short hint beside the writing area suggests writing a long testimony in the contributor's own editor and pasting it, since the browser copy is a convenience, not storage.
4. This amends [ADR 0017](0017-development-environment-and-unstyled-mvp.md) item 8: the autosaved draft is the one permitted case of personal data stored in the browser.

## Consequences

- The draft state, its expiry job, its reminder email and its retention row disappear. The internal ID is assigned at first submission.
- The main residual risk is a shared device, where the next user of the same browser profile could read a draft. The 7-day expiry, deletion on submission and the discard button limit it; the privacy notice explains it.
- A contributor who changes device or browser profile does not find their draft. Revisit if contributors report lost work.
- The legal review ([ADR 0007](0007-privacy-review-path.md)) confirms that the consent exemption covers this use.
