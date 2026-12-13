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
| `parental_scope_version` | `line(20)?` | evidence | Required on the parental path. Advance only when the publication purpose or consent scope materially changes; later revisions can use standing authorization only within the same version. |
| `parental_authorization` | `ref(ConsentRecord)?` | evidence | For a later under-16 revision, points to the same testimony's directly confirmed parent authorization, rather than repeating the parent link. |
| `parental_consent_at` | `instant?` | evidence | Set on the revision directly confirmed by a parent, not copied to later revisions. |
| `parental_revoked_at` | `instant?` | evidence | Set on a directly confirmed authorization after a verified parent withdrawal; no later revision may rely on it. |
| `parental_method` | `enum(email-link)?` | evidence | Set with direct parent confirmation. Verification data itself, such as the parent's email, is deleted once verification completes (CNIL Recommendation 7, legal research section 4). |

Constraints:

1. `revision` is required before withdrawal and belongs to `testimony`. It is absent from the retained evidence after its revision row is erased.
2. `(consent_path = 'parental') = (declared_age_band = 'under-16')`.
3. `parental_scope_version` is present exactly on the parental path. `parental_consent_at` and `parental_method` are present together. `parental_revoked_at` requires `parental_consent_at` and is later than it. A direct confirmation and `parental_authorization` cannot both be present. All parental fields are absent on the self-consent path.
4. `parental_authorization` points to another record for the same testimony with a direct `parental_consent_at`, the same `parental_scope_version`, and a revision that was approved and publicly exposed after that confirmation. The linked record cannot point onward to another authorization. Historical links remain after a later revocation as evidence, not as permission for new publication.
5. Domain layer: the first publication on the parental path requires direct confirmation for the exact revision being approved. A changed candidate before that first publication invalidates its outstanding parent link. After that publication, a later under-16 revision may use the standing authorization within the same scope only if it has not been revoked; it still needs its own contributor consent and review. A scope-version change requires direct parent confirmation of a new candidate before publication. The confirmation screen identifies the revision being approved and never silently substitutes newer text.
6. If a parent withdraws authorization, no further revision may rely on it. Triage a credible request promptly, block project-controlled output still relying on that authorization while verification proceeds, and use the privacy case to correct affected hosted editions. Do not erase content solely on an unverified claim. Record verified revocation on the directly confirmed record. A current self-consented revision from a contributor now aged 16 or over does not rely on the earlier parent authorization.

At final evidence expiry, delete later records before the directly confirmed record they reference. The default restrictive reference policy prevents the authorization evidence from disappearing while dependent evidence remains.

The parental flow and its threshold are decided in [ADR 0013](../../decisions/0013-legal-bases-and-minors.md) (#12, #17).
