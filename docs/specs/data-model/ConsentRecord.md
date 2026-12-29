# ConsentRecord

Evidence.

Kept to show that publication was lawful (legal research, sections 2 to 4). One record per submitted revision, including each submitted correction. Re-ask the age band at each submission. The consent path of the currently approved public revision governs its publication restrictions; older records remain evidence for their own revisions.

## Policies

`evidence(consent)` covers consent and age evidence used to show lawful publication. It is not public or exported. Authorized consent and compliance operations use it. It is kept while the testimony is published, then only minimal evidence for [`five-years`](../data-model.md#named-durations) after withdrawal ([retention](../retention.md#schedule), row 12). The revision reference is cleared when its row is erased.

`managed(parent-withdrawal)` covers the hash used to verify a parental withdrawal through the receipt link. It is not public or exported and is cleared when the testimony is withdrawn.

Personal data: Consent and age evidence can relate to the contributor or parent through the testimony and revision; reduction does not by itself establish anonymity.

Field|Type|Policy|Notes
-|-|-|-
`testimony`|`ref(Testimony)`|`evidence(consent)`|A published testimony retains its tombstone row; delete consent records first if a never-published testimony is deleted.
`revision`|`unique ref(Revision, nullify)?`|`evidence(consent)`|The exact submitted candidate while its revision row exists; cleared when that row is erased after withdrawal
`publication_consent_at`|`instant`|`evidence(consent)`|The final submission action next to the publication message, which records consent to publication and sensitive self-disclosure together ([ADR 0013](../../decisions/0013-legal-bases-and-minors.md), D6).
`licence_grant_version`|`line(20)`|`evidence(consent)`|Version of the CC BY 4.0 plus project-grant text accepted (ADR 0009)
`terms_version`, `privacy_notice_version`|`line(20)`|`evidence(consent)`|Versions shown at submission
`consent_locale`|`enum(en, fr)`|`evidence(consent)`|Language of the texts shown
`declared_age_band`|`enum(under-16, 16-or-over)`|`evidence(consent)`|Single threshold (ADR 0013, D4). Not the exact age.
`consent_path`|`enum(self, parental)`|`evidence(consent)`
`parental_consent_at`|`instant?`|`evidence(consent)`|Set only on the first revision directly confirmed by a parent. That authorization covers publishing this testimony on the public website and in downloadable editions, including later approved edits.
`parental_method`|`enum(email-link)?`|`evidence(consent)`|Set with direct parent confirmation. The parent's email lives only in the [ParentalRequest](ParentalRequest.md), deleted once confirmation completes (CNIL Recommendation 7, legal research section 4).
`parent_withdrawal_token_hash`|`unique hash?`|`managed(parent-withdrawal)`|Hash of the withdrawal link in the parent's confirmation receipt ([ADR 0042](../../decisions/0042-parallel-parental-confirmation.md)). The token itself is never stored. Cleared when the testimony is withdrawn.

Constraints:

1. `revision` is required before withdrawal and belongs to `testimony`. It is absent from the retained evidence after its revision row is erased.
2. `(consent_path = 'parental') = (declared_age_band = 'under-16')`.
3. `parental_consent_at` and `parental_method` are present together and only on a directly confirmed parental-path record. `parent_withdrawal_token_hash` requires `parental_consent_at`. All parental fields are absent on the self-consent path.
4. Domain layer: the first publication on the parental path requires direct confirmation for the exact revision being approved. Confirmation and moderation proceed in parallel, and whichever completes second publishes ([ParentalRequest](ParentalRequest.md)). If that candidate changes before first publication, obtain a new confirmation. After first publication, later under-16 revisions of the same testimony may rely on that authorization because the purpose remains the same: making the testimony publicly readable on the website and in downloadable editions. Each revision still needs the contributor's consent and moderation. Obtain a fresh parental confirmation before using the testimony for a different purpose, such as a separate promotional use. No scope version, per-edit authorization link or copied parent-consent field is stored. The parent confirmation identifies the first revision and states that it covers future approved edits and these publication channels.
5. A parent's withdrawal of authorization withdraws the testimony through the [deletion lifecycle](../deletion-lifecycle.md#requests). Using the withdrawal link from the confirmation receipt verifies the request. A parent without the link writes to the project: hide the testimony at once and ask the contributor through the account email. If the current approved revision is self-consented by a contributor now aged 16 or over, it does not rely on the parent's authorization: correct only the hosted editions that captured parental-path revisions, through a privacy revision. The withdrawal request is the evidence; no revocation field is kept.

The parental flow and its threshold are decided in [ADR 0013](../../decisions/0013-legal-bases-and-minors.md) (#12, #17).
