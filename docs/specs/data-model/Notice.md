# Notice

Operational.

A third-party notice about published content (DSA art. 16, LCEN; #41).

## Field policy

`managed(notice)`: Non-public notices used to process reports. Collection is limited by the reporting procedure. Retention and deletion depend on the notice category, case, review period and legal duty under the [retention schedule](../retention.md) and [reports specification](../reports.md).

Personal data: Contact details, grounds and references can relate to a notifier, contributor or other identifiable people, depending on the notice.

Field|Type|Policy|Notes
-|-|-|-
`received_at`|`instant`|`managed(notice)`
`channel`|`enum(form, email, post, authority)`|`managed(notice)`
`reason`|`enum(csam, threat, doxxing, about-me, impersonation, secrets, defamation, other-illegal, harassment, spam, other)`|`managed(notice)`|The reason chosen on the form ([reports](../reports.md#reasons))
`priority`|`enum(urgent, high, normal, low)`|`managed(notice)`|Derived from the reason; reporter history does not lower it ([reports](../reports.md#who-can-report-and-limits))
`confirmed_at`|`instant?`|`managed(notice)`|When the reporter confirmed their email; absent for anonymous reports of child sexual abuse material
`testimony_public_id`|`public_id`|`managed(notice)`
`notifier_contact`|`text(1000)?`|`managed(notice)`|Only what the notifier gives and the procedure needs
`reply_locale`|`enum(en, fr)?`|`managed(notice)`|Language of the form when a reporter without an account gives email contact. Reuse for later automated replies about this notice ([ADR 0043](../../decisions/0043-reviewable-bilingual-messages.md)).
`grounds`|`text(5000)`|`managed(notice)`
`outcome`|`enum(no-action, returned, removed, quarantined, referred)?`|`managed(notice)`
`outcome_at`|`instant?`|`managed(notice)`

Constraints:

1. `(outcome IS NULL) = (outcome_at IS NULL)`.
