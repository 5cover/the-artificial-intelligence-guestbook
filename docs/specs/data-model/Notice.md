# Notice

Status: Accepted (2026-11-20; amended 2026-11-28)

Operational.

A third-party notice about published content (DSA art. 16, LCEN; #41).

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `received_at` | `instant` | operational | |
| `channel` | `enum(form, email, post, authority)` | operational | |
| `reason` | `enum(csam, threat, doxxing, about-me, impersonation, secrets, defamation, other-illegal, harassment, spam, other)` | operational | The reason chosen on the form ([reports](../reports.md#reasons)) |
| `priority` | `enum(urgent, high, normal, low)` | operational | Derived from the reason, lowered for repeatedly unfounded reporters |
| `confirmed_at` | `instant?` | operational | When the reporter confirmed their email; absent for anonymous reports of child sexual abuse material |
| `auto_hidden` | `bool` | operational | Whether this notice triggered the capped automatic hiding ([reports](../reports.md#what-a-report-triggers), item 4) |
| `testimony_public_id` | `public_id` | operational | |
| `notifier_contact` | `text(1000)?` | operational | Only what the notifier gives and the procedure needs |
| `grounds` | `text(5000)` | operational | |
| `outcome` | `enum(no-action, returned, removed, quarantined, referred)?` | operational | |
| `outcome_at` | `instant?` | operational | |

Constraints:

1. `(outcome IS NULL) = (outcome_at IS NULL)`.
