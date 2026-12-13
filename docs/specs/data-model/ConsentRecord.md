# ConsentRecord

Evidence.

Kept to show that publication was lawful (legal research, sections 2 to 4). One record per submission, and per correction.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)` | evidence | |
| `revision_sequence` | `pos` | evidence | The exact submitted candidate within the testimony; remains usable as evidence after its revision row and content are erased |
| `publication_consent_at` | `instant` | evidence | The single publication statement, which is also the explicit consent to sensitive self-disclosure under GDPR art. 9(2)(a) (ADR 0013, D6). One field, so the two consents cannot diverge. |
| `licence_grant_version` | `line(20)` | evidence | Version of the CC BY 4.0 plus project-grant text accepted (ADR 0009) |
| `terms_version`, `privacy_notice_version` | `line(20)` | evidence | Versions shown at submission |
| `consent_locale` | `enum(en, fr)` | evidence | Language of the texts shown |
| `declared_age_band` | `enum(under-16, 16-or-over)` | evidence | Single threshold (ADR 0013, D4). Not the exact age. |
| `consent_path` | `enum(self, parental)` | evidence | |
| `parental_consent_at` | `instant?` | evidence | Parental path only |
| `parental_method` | `enum(email-link)?` | evidence | Parental path only. Verification data itself, such as the parent's email, is deleted once verification completes (CNIL Recommendation 7, legal research section 4). |

Constraints:

1. `(consent_path = 'parental') = (declared_age_band = 'under-16')`.
2. `parental_consent_at IS NOT NULL` implies `consent_path = 'parental'`, and `(parental_consent_at IS NULL) = (parental_method IS NULL)`.
3. Domain layer: a testimony on the parental path cannot be published before `parental_consent_at` is set for the exact revision sequence being approved. A changed candidate invalidates an outstanding parental link and requires new parental confirmation; an old confirmation cannot authorize it. The confirmation screen identifies the revision being approved and never silently substitutes newer text.

The parental flow and its threshold are decided in [ADR 0013](../../decisions/0013-legal-bases-and-minors.md) (#12, #17).
