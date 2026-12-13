# ConsentRecord

Evidence.

Kept to show that publication was lawful (legal research, sections 2 to 4). One record per submitted revision, including each submitted correction. Re-ask the age band at each submission. The consent path of the currently approved public revision governs its publication restrictions; older records remain evidence for their own revisions.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `testimony` | `ref(Testimony)` | evidence | A published testimony retains its tombstone row; delete consent records first if a never-published testimony is deleted. |
| `revision` | `unique ref(Revision, nullify)?` | evidence | The exact submitted candidate while its revision row exists; cleared when that row is erased after withdrawal |
| `publication_consent_at` | `instant` | evidence | The single publication statement, which is also the explicit consent to sensitive self-disclosure under GDPR art. 9(2)(a) (ADR 0013, D6). One field, so the two consents cannot diverge. |
| `licence_grant_version` | `line(20)` | evidence | Version of the CC BY 4.0 plus project-grant text accepted (ADR 0009) |
| `terms_version`, `privacy_notice_version` | `line(20)` | evidence | Versions shown at submission |
| `consent_locale` | `enum(en, fr)` | evidence | Language of the texts shown |
| `declared_age_band` | `enum(under-16, 16-or-over)` | evidence | Single threshold (ADR 0013, D4). Not the exact age. |
| `consent_path` | `enum(self, parental)` | evidence | |
| `parental_consent_at` | `instant?` | evidence | Set only on the first revision directly confirmed by a parent. That authorization covers publishing this testimony on the public website and in downloadable editions, including later approved edits. |
| `parental_revoked_at` | `instant?` | evidence | Set on a directly confirmed authorization after a verified parent withdrawal; no later revision may rely on it. |
| `parental_method` | `enum(email-link)?` | evidence | Set with direct parent confirmation. Verification data itself, such as the parent's email, is deleted once verification completes (CNIL Recommendation 7, legal research section 4). |

Constraints:

1. `revision` is required before withdrawal and belongs to `testimony`. It is absent from the retained evidence after its revision row is erased.
2. `(consent_path = 'parental') = (declared_age_band = 'under-16')`.
3. `parental_consent_at` and `parental_method` are present together and only on a directly confirmed parental-path record. `parental_revoked_at` requires `parental_consent_at` and is later than it. All parental fields are absent on the self-consent path.
4. Domain layer: the first publication on the parental path requires direct confirmation for the exact revision being approved. If that candidate changes before first publication, obtain a new confirmation. After first publication, later under-16 revisions of the same testimony may rely on that authorization because the purpose remains the same: making the testimony publicly readable on the website and in downloadable editions. Each revision still needs the contributor's consent and moderation. Obtain a fresh parental confirmation before using the testimony for a different purpose, such as a separate promotional use. No scope version, per-edit authorization link or copied parent-consent field is stored. The parent confirmation identifies the first revision and states that it covers future approved edits and these publication channels.
5. If a parent withdraws authorization, no further under-16 revision may rely on it. Triage a credible request promptly, block project-controlled output still relying on that authorization while verification proceeds, and use the privacy case to correct affected hosted editions. Do not erase content solely on an unverified claim. Record verified revocation on the original authorization record. A current self-consented revision from a contributor now aged 16 or over does not rely on the earlier parent authorization.

The parental flow and its threshold are decided in [ADR 0013](../../decisions/0013-legal-bases-and-minors.md) (#12, #17).
