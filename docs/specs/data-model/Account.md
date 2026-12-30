# Account

Private.

The private identity behind contributions ([privacy assumptions](../../constitution/privacy-assumptions.md) 2 and 3).

An account is created by its first successful sign-in, never by a sign-in request ([ADR 0036](../../decisions/0036-create-accounts-at-first-sign-in.md)). Until then the address exists only in the [SignInToken](SignInToken.md). The account email cannot be changed in the first release; a contributor who loses access to their mailbox uses the general privacy request path.

## Policies

`managed(account)` covers account service and restriction data. It is not public or exported; account and authorized restriction operations use it, and the contributor sees only the account information those operations permit. Retention and deletion follow [retention](../retention.md#schedule), rows 4-6, and the closure rule below.

Personal data: The email is contact data; other account data can relate to the contributor through the account.

Field|Type|Policy|Notes
-|-|-|-
`internal_id`|`unique id`|`managed(account)`|Never exposed
`email`|`unique email`|`managed(account)`|The only contact and withdrawal channel
`created_at`|`instant`|`managed(account)`|The first successful sign-in
`last_sign_in_at`|`instant`|`managed(account)`
`interface_locale`|`enum(en, fr)`|`managed(account)`|Used for mail addressed to this account ([ADR 0043](../../decisions/0043-reviewable-bilingual-messages.md)); independent of the testimony language
`state`|`enum(active, restricted, held)`|`managed(account)`|`held`: closure waits for a legal hold to end; see the closing rules below
`restriction_reason`|`line(200)?`|`managed(account)`|Publishing rule cited (moderation principles, "Practice" 1)

On the first successful sign-in, save the language of the sign-in confirmation page as `interface_locale`. While signed in, explicitly choosing a language with the site's language switch updates this preference. Following a localized link, a later sign-in, or a change to the browser's language does not overwrite it. The browser language only suggests the interface language on a neutral URL, as described in [ADR 0043](../../decisions/0043-reviewable-bilingual-messages.md).

A restricted account is read-and-delete only: it can sign in, view, hide, withdraw and close, and cannot submit or edit. A restriction lasts until a `lift-restriction` decision ([ModerationRecord](ModerationRecord.md)).

Field|Active|Restricted|Held
-|-|-|-
`restriction_reason`|Absent|Required|Absent

Constraints:

1. `last_sign_in_at` is not earlier than `created_at`.

Closing an account withdraws its testimony, then writes the account's [IdentificationRecord](IdentificationRecord.md) and deletes the account row as the final phase of the [withdrawal procedure](../deletion-lifecycle.md#testimony-withdrawal-procedure) ([ADR 0037](../../decisions/0037-first-release-identification-records.md)). No closed account is retained.

If the testimony has an active legal hold when closure is requested, the account moves to `held`, and the closure waits. An account is `held` exactly as long as that hold is active. When the hold ends, the withdrawal and the final phase run. An account moves to `held` only from `active`. A `restricted` account whose closure waits stays `restricted`: if the restriction is lifted first, the account moves to `held`; if the hold ends first, the closure completes. A `held` account can sign in and view its status, and cannot submit or edit. Its page says only that the closure is in progress, never that a hold exists.

No names, photos, phone numbers, postal addresses or identity-provider data are collected.
