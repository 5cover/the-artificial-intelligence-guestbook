# Account

Private.

The private identity behind contributions ([privacy assumptions](../../constitution/privacy-assumptions.md) 2 and 3).

An account is created by its first successful sign-in, never by a sign-in request ([ADR 0036](../../decisions/0036-create-accounts-at-first-sign-in.md)). Until then the address exists only in the [SignInToken](SignInToken.md). The account email cannot be changed in the first release; a contributor who loses access to their mailbox uses the general privacy request path.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `internal_id` | `unique id` | private | Never exposed |
| `email` | `unique email` | private | The only contact and withdrawal channel |
| `created_at` | `instant` | private | The first successful sign-in |
| `last_sign_in_at` | `instant` | private | |
| `interface_locale` | `enum(en, fr)` | private | Used for mail addressed to this account ([ADR 0043](../../decisions/0043-reviewable-bilingual-messages.md)); independent of the testimony language |
| `state` | `enum(active, restricted)` | operational | |
| `restriction_reason` | `line(200)?` | operational | Publishing rule cited (moderation principles, "Practice" 1) |

On the first successful sign-in, save the language of the sign-in confirmation page as `interface_locale`. While signed in, explicitly choosing a language with the site's language switch updates this preference. Following a localized link, a later sign-in, or a change to the browser's language does not overwrite it. The browser language only suggests the interface language on a neutral URL, as described in [ADR 0043](../../decisions/0043-reviewable-bilingual-messages.md).

A restricted account is read-and-delete only: it can sign in, view, hide, withdraw and close, and cannot submit or edit. A restriction lasts until a `lift-restriction` decision ([ModerationRecord](ModerationRecord.md)).

| Field | Active | Restricted |
| --- | --- | --- |
| `restriction_reason` | Absent | Required |

Constraints:

1. `last_sign_in_at` is not earlier than `created_at`.

Closing an account withdraws its testimony, writes the account's [IdentificationRecord](IdentificationRecord.md) and deletes the account row in the same operation ([ADR 0037](../../decisions/0037-first-release-identification-records.md)). No closed account is retained.

No names, photos, phone numbers, postal addresses or identity-provider data are collected.
