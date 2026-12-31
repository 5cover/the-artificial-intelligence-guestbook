# Testimony

The primary object. **One testimony per account.** A contributor who has more to say edits their testimony ([Revision](Revision.md)) rather than adding another, so the guestbook does not turn into a blogging platform, and the number of testimonies tracks the number of people who took part. Signing in with another address remains possible, so the count is an indicator, not a proof.

Personal data: The account link, content and metadata can relate to a contributor or others; a public or pseudonymous value is not automatically anonymous.

Field|Type|Policy|Notes
-|-|-|-
`internal_id`|`unique id`|`managed`|Assigned at first submission; stable for the object's whole life ([identifiers](../identifiers.md#testimony-identifiers))
`public_id`|`unique public_id?`|`publishable`|Assigned at first publication; never reused ([identifiers](../identifiers.md#public-id-syntax))
`account`|`unique ref(Account)?`|`managed`|Never public, never exported.
`state`|`enum(submitted, published, awaiting-edit, withdrawn)`|`managed`|See [State transitions](#state-transitions)
`active_legal_hold`|`ref(ModerationRecord)?`|`managed`|Points to the moderation record that opened the current hold ([Active legal hold (operational)](#active-legal-hold-operational))
`contributor_hiding`|`enum(manual, until-approved)?`|`managed`|Absent when the contributor permits visibility. See [Contributor hiding](#contributor-hiding).
`public_revision`|`derived ref(Revision)?`|`publishable`|In `published`, `archived_revision`; absent otherwise. Shown only when public access is permitted ([state transitions](#state-transitions)).
`archived_revision`|`ref(Revision)?`|`publishable`|The retained approved baseline; editions select it only while the testimony is eligible ([Revision](Revision.md), rule 8).
`body`|`derived markdown(50000)?`|`publishable`|The body of `public_revision`; absent when the reference is absent.
`received_at`|`instant?`|`managed`|First submission. Decides the [edition period](../data-model.md#edition-periods).
`published_at`|`instant?`|`publishable(date)`|First publication. Published and exported as its UTC date only, to limit correlation with events ([threat model](../threat-model.md#content)).
`withdrawn_at`|`instant?`|`managed`|Kept privately to schedule privacy revisions, and cleared once the privacy revision that removes the testimony is published. Never public.
`edition_period`|`derived year?`|`publishable`|The UTC year of `received_at` when present; absent otherwise ([edition periods](../data-model.md#edition-periods)).
`licence`|`enum(CC-BY-4.0)?`|`publishable`|Stored per testimony so a future change does not rewrite history (ADR 0009)

Field policy: `publishable` permits a public representation only where the [public access rule and tombstone rules](#state-transitions) allow it. The revision references identify sources for an approved content projection; their internal reference values are never exported. `publishable(date)` permits only the UTC date of the instant. `managed` fields are nonpublic data used for identity linkage, restrictions and lifecycle work; the state-presence table, [deletion lifecycle](../deletion-lifecycle.md) and [retention schedule](../retention.md) govern their clearing and retention.

Controlled values are the named enumerations in the [data model](../data-model.md#named-enumerations).

Attribution is not a stored string. It is derived from the selected revision's public identity ([PublicIdentity](PublicIdentity.md)): `identity_mode` and, for named and pseudonymous testimonies, `display_name`. An anonymous testimony has no attribution value at all, and interfaces and citations render it with the localized label "Anonymous" or "Anonyme". A pseudonymous contributor who calls themselves "Anonymous" therefore stays distinguishable from an anonymous testimony in the data. The rendered attribution string of ADR 0009 is produced from these fields at display and export time.

Field|Submitted|Published|Awaiting edit|Withdrawn
-|-|-|-|-
`public_id`|Absent|Required|Required|Required
`account`|Required|Required|Required|Absent
`active_legal_hold`|Optional|Optional|Optional|Absent
`contributor_hiding`|Absent|Optional|Optional|Absent
`public_revision`|Absent|Required|Absent|Absent
`archived_revision`|Absent|Required|Optional|Absent
`received_at`, `edition_period`|Required|Required|Required|Absent
`published_at`|Absent|Required|Required|Absent
`withdrawn_at`|Absent|Absent|Absent|Optional, cleared when the privacy revision is published
`licence`|Required|Required|Required|Absent

## Writing a testimony

Follow the [founding plan's submission format](../../plans/main.md#submission-format) and the [mission's invitation to anybody](../../constitution/mission.md#who-may-contribute). Put the following guidance next to the writing area as visible text that remains while the contributor types, not as placeholder text. The question is an invitation, not something contributors have to answer.

Language|Time capsule prompt|Reassurance
-|-|-
English|Imagine someone opening this time capsule decades from now. What would you like them to know about living in the AI era today?|A few sentences are enough. You don't need to be an expert or even use AI. A detail from your daily life belongs here just as much as a long account.
French|Imaginez que quelqu'un ouvre cette capsule temporelle dans quelques décennies. Qu'aimeriez-vous lui raconter de ce que vous vivez aujourd'hui, à l'ère de l'IA ?|Quelques phrases suffisent. Pas besoin d'être spécialiste ni d'utiliser l'IA. Un détail de votre quotidien a autant sa place ici qu'un long récit.

Put the writing area before optional structured fields. Group those fields separately and make it clear they can be skipped. Keep required publication choices distinct. Do not set a target word count or use length as a measure of a testimony's value.

The server stores nothing before submission ([ADR 0035](../../decisions/0035-browser-only-drafts.md)). With JavaScript, the form autosaves its fields in the browser's `localStorage`, deletes that copy on successful submission, and discards it 7 days after its last change, checked when the form loads. Next to the form, say that the text is saved on this device only, offer a button to discard it, and suggest writing a long testimony in one's own editor and pasting it. Without JavaScript the form works without autosave. Submitting is how a contributor saves: submitted text stays private until review and can still be edited or cancelled.

On the live testimony page, offer a short invitation to sign the guestbook before the testimony body, so readers do not have to finish a long account to see that a brief one is welcome. Keep the invitation outside the contributor's text and out of archived renderings.

## Text format

The body is CommonMark 0.31.2 source text, of type `markdown(50000)`. The maximum of 50,000 characters stops abuse without constraining a long essay, and is reviewed if real testimonies approach it. The body is trimmed and has at least one non-whitespace character.

The original language is the declared language of the selected approved revision, not a separate testimony field. A contributor may correct it while editing the body.

The contributor declares the testimony's main language from a selector of localized language names, preselected from the interface locale. "Other" accepts a free language name, which the custodian maps to a BCP 47 tag during review. A testimony that mixes languages, such as French text with English quotes, is tagged with its main language. The `mul` tag ("Multiple languages") is not offered: it names no language, so screen readers, search and font selection gain nothing from it, and W3C advises a specific tag instead ([Choosing a language tag](https://www.w3.org/International/questions/qa-choosing-language-tags)). Marking other-language passages inside a testimony is deferred ([roadmap](../../roadmap.md#deferred-capabilities)). The candidate's language remains private until approval; a returned edit leaves the current public language unchanged. Public HTML marks the rendered testimony with the approved revision's language.

1. Only CommonMark is accepted, with no extensions (no tables, footnotes or task lists).
2. Raw HTML is never rendered: the renderer runs with HTML disabled, so any HTML in the source shows as literal text.
3. Images are never rendered. Image syntax is shown as its alternative text, or as a plain link.
4. Links are rendered only for `https` and `http` URLs, with `rel="ugc nofollow noopener"`. Any other scheme is shown as text.
5. Rendering uses a maintained CommonMark library, for example markdown-it-py (4.3.0 on PyPI on 2026-11-19), and the HTML output is passed through an allow-list sanitizer, for example nh3 (0.3.8), as a second barrier. The Content-Security-Policy of the threat model still applies.
6. The editor offers "Write" and "Preview" tabs. Editing opens on "Write"; reading a testimony shows the rendered text. The rendered form looks like the markup, which keeps the interpretability burden close to plain text's.
7. The search vector is built from the rendered text, not from the markup.
8. Headings are rebased when rendered, so that a testimony never repeats the page's `h1`. A heading of level `n` in the source is rendered at level `n + b`, where `b` is the base level configured for the context (for example the testimony page, a listing or an edition's HTML). A level above 6 is rendered as a `div` with `role="heading"` and `aria-level` set to the computed level. The source text is not changed. The live rendering follows the shared [website design](../website-design.md#elements-and-interaction).

In editions, the source text is the canonical body. It is valid UTF-8 plain text and readable as such; the HTML rendering is derived ([archive format](../archive-format.md#testimony-record)).

## State transitions

Review applies to [revisions](Revision.md). Returning an edit does not change the testimony's state when the previous public version is still safe.

```mermaid
stateDiagram-v2
    state "Awaiting edit" as awaiting_edit
    [*] --> submitted: submit
    submitted --> submitted: edit or return
    submitted --> published: first approval and required consent
    submitted --> [*]: cancel, refuse, expire after return or remove under protocol
    published --> published: edit, approval or return to safe version
    published --> awaiting_edit: moderation hide or conflicting age declaration
    published --> withdrawn: withdrawal or removal
    awaiting_edit --> awaiting_edit: edit or return correction
    awaiting_edit --> published: approve correction or clear mistaken hiding
    awaiting_edit --> withdrawn: withdrawal or removal
    withdrawn --> [*]
```

From|To|Who|Effect
-|-|-|-
none|`submitted`|contributor|Assign `internal_id`; write consent and receipt time. The edition period is derived from receipt time. The first pending revision holds the body and its declared language.
`submitted`|`submitted`|contributor or moderator|An edit adds a pending revision; a return leaves the testimony unpublished.
`submitted`|`published`|moderator|Approve the consented revision, assign `public_id` and `published_at`, and update public discovery. On the parental path, direct confirmation of the same revision or valid standing authorization is required before approval ([ParentalRequest](ParentalRequest.md)).
`published`|`published`|contributor or moderator|An edit remains private until it has approval and the required consent. A return leaves a previously approved version in place if safe and otherwise eligible ([Revision](Revision.md)).
`published`|`awaiting-edit`|moderator|Hide the testimony for an ordinary correction or pending impersonation review. The derived public revision becomes absent. Retain the public ID and original publication time, and retain the archived revision unless a secret purge makes it unusable.
`published`|`awaiting-edit`|contributor submission|Accepting an under-16 edit when the approved baseline is self-consented puts the testimony in [age-declaration review](#conflicting-age-declaration) in the same transaction. Retain the public ID, original publication time and baseline for the custodian to assess.
`awaiting-edit`|`awaiting-edit`|contributor or moderator|The contributor submits a correction, or the moderator returns it for another edit. Nothing becomes public.
`awaiting-edit`|`published`|moderator|Install a correction after approval and any required parent confirmation, or have the moderator explicitly restore a retained safe approved version by a targeted `approve` decision if no correction remains necessary. Keep the public ID and original publication time.
`published` or `awaiting-edit`|`withdrawn`|contributor or moderator|On verified withdrawal, or when a scheduled removal falls due, run the deletion lifecycle and leave a tombstone. A removal first hides a published testimony in `awaiting-edit`; it withdraws at once only when the illegal-content protocol authorizes disposal ([deferred effects](ModerationRecord.md#deferred-effects)).
`submitted`|deleted|system|Only if the latest revision was returned and the contributor did not edit it within the [retention period and reminder rule](../retention.md#schedule).
`submitted`|deleted|system|On the parental path, the current candidate's parental request expired unconfirmed ([ParentalRequest](ParentalRequest.md)). The contributor is told and can submit again.
`submitted`|deleted|system|An unmoderated first submission expires `routine-case-retention` after submission. The contributor is told, as for an expired parental request.
`submitted`|deleted|contributor|Cancel a never-published submission. Clear its content and consent; no public tombstone is needed. A legal hold may delay erasure.
`submitted`|deleted|moderator or system|An ordinary final refusal is erased promptly subject to holds, the erase order and recovery-log requirements. A scheduled `unreviewable` closure is erased when due ([deferred effects](ModerationRecord.md#deferred-effects)); until then it stays private and out of the review queue, and the contributor can cancel it. No public ID or tombstone is created.
`submitted`|deleted|moderator|Remove a never-published testimony only when authorized under the illegal-content protocol. No public ID is assigned.

Access and transition rules:

- **Public access rule:** testimony content is eligible only when its `state` is `published` and both `contributor_hiding` and `active_legal_hold` are absent. Only the approved public revision can be served. Apply this same rule to public pages, data endpoints, indexes, search and selection for new editions. Ineligible testimonies answer the same 404 at their URLs, except `withdrawn`, which answers 410 with the permanent tombstone ([identifiers](../identifiers.md#http-semantics-by-testimony-state)).
- **Transition rule:** no path leads from `withdrawn` back to `published`. A contributor who changes their mind submits a new testimony, which gets a new `public_id`; the withdrawn one no longer counts against the one-testimony rule because its account link is cleared.

Constraints:

1. A withdrawal request on a testimony under legal hold is recorded and answered within the deadline, but executed only once the hold ends. Without a hold, withdrawal proceeds normally in every state. Process a pending verified withdrawal before allowing public access again. Erasure can be limited where the data is needed for legal claims or a legal obligation (GDPR art. 17(3); to be confirmed in #41's open items).
2. While an `unreviewable` closure or removal is scheduled, the contributor cannot submit an edit ([deferred effects](ModerationRecord.md#deferred-effects)).
3. Consent records for public revisions remain evidence while the testimony has a `public_revision`. A later correction uses its own age declaration and consent record; approving it applies the publication restrictions of that record without changing the consent evidence or captured identity of earlier revisions.
4. **Domain layer:** the revision named by `archived_revision`, when present, has a body and is `approved`.

## Conflicting age declaration

When a previously published testimony has a self-consented baseline and the contributor submits an under-16 edit, keep the baseline private in `awaiting-edit` while the custodian checks the conflict ([ADR 0042](../../decisions/0042-parallel-parental-confirmation.md)). This applies even when standing authorization covers the edit or a contributor hide already blocks access. The custodian may review the earlier baseline and take necessary protective action while the new candidate awaits confirmation, but cannot approve that unconfirmed candidate. Changing contributor hiding, returning or cancelling the edit, letting its parent link expire, or submitting another edit does not restore the baseline. Only a safe, properly authorized replacement can be installed, or the custodian can explicitly restore the retained baseline after resolving the conflict and establishing that the earlier consent remains valid. Existing holds, withdrawals and contributor hiding still apply. The temporary hide excludes the testimony from new edition selection without changing released editions.

## Active legal hold (operational)

A testimony is quarantined when its `active_legal_hold` field is present. Quarantine is an access restriction under the [illegal-content protocol](../../operations/illegal-content.md), not a lifecycle state or a separate object. Each testimony has zero or one active hold and may have many moderation records over time. The active reference must point to a `quarantine` decision whose existing `testimony` reference points back to the same testimony.

1. A moderator may open a hold on a `submitted`, `published` or `awaiting-edit` testimony. A report alone never opens one. Starting an additional notice review does not create a second hold or replace the first record.
2. Opening the hold writes the moderation record and sets the reference together. It keeps the lifecycle state, publication identity, archived revision and revision contents intact. It blocks public and contributor access to the content and ordinary edits, reviews and expiry. The contributor's account page shows only a neutral status, "Temporarily unavailable while we review it" ("Temporairement indisponible pendant notre examen"), with no reason, so the page itself never tips anyone off. The moderation interface shows metadata by default; access to the text follows the illegal-content protocol. Any public derivative is invalidated as part of hiding.
3. An authorized release writes a `lift-hold` moderation record, citing the authorizing rule in `reason`, and clears the reference in the same transaction. It keeps the opening moderation record and does not itself change state or revisions. A hold is never cleared outside this decision ([ADR 0024](../../decisions/0024-lift-hold-decision-and-parental-link-lifetime.md)). An unfounded report therefore does not turn a submission into a publication or expose a testimony already awaiting an edit. If a correction or removal is required, apply the authorized outcome before release or atomically with it, so there is no window in which the unsafe version is public. Only the protocol may authorize disposal during a hold: leave a tombstone if previously published, otherwise delete without assigning a public ID.
4. Keep the opening moderation record while it is referenced by an active hold, and keep it with its `lift-hold` record afterwards. Record the disposition under the moderation and evidence retention rules.

## Tombstone

What remains publicly of a withdrawn or removed testimony: its `public_id` and the fact that it was withdrawn. It is not a separate object: the testimony row is reduced to the Withdrawn column above, including its internal key, an opaque identifier kept while the journal may refer to it, and its private `withdrawn_at` until the privacy revision is published.

Nothing else is shown or exported: no text, identity, language, country, edition labels, cause or date. Contributor withdrawal and moderation removal look the same publicly, so a tombstone never says "removed for illegal content". The cause stays in the operational records for as long as they are retained. The withdrawal date is not shown either, even coarsened to the month, because no reader or mirror needs it and each published detail narrows who withdrew and when.

## Contributor hiding

1. A signed-in owner can change hiding for a previously published testimony, including in `awaiting-edit`. Hiding immediately blocks public access and invalidates affected public output. It does not erase content or revise published editions. Hidden testimonies are excluded from new editions while hidden.
2. The owner can hide manually at any time or choose "Hide until changes are approved" when submitting an edit or while an edit is pending. The submit-and-hide operation stores the pending edit and sets hiding together. A return or cancellation does not clear hiding. The owner can switch an existing hide to manual or clear it without waiting for review; clearing it never exposes unapproved text or overrides moderation or legal hold.
3. Approval of the current pending edit installs the approved revision and clears `until-approved` in the same transaction. It never clears `manual` or a legal hold. If a legal hold blocks approval, defer approval until permitted. An approval of a stale revision must not publish it or clear hiding.
4. Keep "Hide from the website" independent from editing. Explain that the approved version stays visible by default, and offer hiding until approval. If the submission instead triggers [age-declaration review](#conflicting-age-declaration), explain that the previous version will be hidden while it is checked. When clearing contributor hiding, explain whether the last approved version will appear or another block remains. Link to the [secret purge procedure](../../procedures/moderate-testimonies.md#a-testimony-contains-a-secret): hiding and editing alone do not purge copies.
