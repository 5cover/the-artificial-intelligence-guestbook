# Notice

Operational.

A third-party notice about published content (DSA art. 16, LCEN; #41).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `received_at` | `instant` | operational | |
| `channel` | `enum(form, email, post, authority)` | operational | |
| `reason` | `enum(csam, threat, doxxing, about-me, impersonation, secrets, defamation, other-illegal, harassment, spam, other)` | operational | The reason chosen on the form ([reports](../reports.md#reasons)) |
| `priority` | `enum(urgent, high, normal, low)` | operational | Derived from the reason; reporter history does not lower it ([reports](../reports.md#who-can-report-and-limits)) |
| `confirmed_at` | `instant?` | operational | When the reporter confirmed their email; absent for anonymous reports of child sexual abuse material |
| `testimony_public_id` | `public_id` | operational | |
| `notifier_contact` | `text(1000)?` | operational | Only what the notifier gives and the procedure needs |
| `reply_locale` | `enum(en, fr)?` | operational | Language of the form when a reporter without an account gives email contact. Reuse for later automated replies about this notice ([ADR 0043](../../decisions/0043-reviewable-bilingual-messages.md)). |
| `grounds` | `text(5000)` | operational | |
| `outcome` | `enum(no-action, returned, removed, quarantined, referred)?` | operational | |
| `outcome_at` | `instant?` | operational | |

Constraints:

1. `(outcome IS NULL) = (outcome_at IS NULL)`.
