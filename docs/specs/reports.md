# Reports

Issue: #41

Basis: [publishing rules](../legal/publishing-rules.md); [illegal-content protocol](../operations/illegal-content.md); [Revision](data-model/Revision.md) and [Notice](data-model/Notice.md); [threat model](threat-model.md#availability-and-abuse-at-scale); DSA arts. 16 and 17 as summarized in the [legal research](../research/legal-landscape.md#dsa-information-society-services-and-lcen-hosting-duties); [moderation-failures research](../research/moderation-failures.md).

Anyone can report a published testimony. Reports are requests for the custodian's attention, not votes: their number never decides an edit, hiding or removal.

## Reasons

The report form asks for one reason. Each maps to a publishing rule, so that the decision cites the same code.

Reason shown to the reporter|Rule|Priority
-|-|-
Child sexual abuse material|`illegal`|Urgent
A threat to someone's life or safety|`threat`|Urgent
It exposes someone's address, contact details or other identifying information|`third-party-privacy` (doxxing)|Urgent
It is about me, or names me, and exposes my private life|`third-party-privacy`|High
Someone is publishing under my name, or under the name of a person I represent|`impersonation`|High
It contains a password, key or other secret|`secrets`|High
It makes false or damaging accusations against an identifiable person|`defamation`|Normal
Other illegal content: hatred, terrorism|`illegal`|Normal
Harassment|`harassment`|Normal
Spam, advertising, or not a testimony|`spam`, `advertising`, `not-testimony`|Low
Something else|none|Low

A contributor who wants to change or remove their own testimony is sent to editing or withdrawal instead, which need no report.

The form asks for the reasons, the exact passage where relevant, and a statement of good faith (DSA art. 16(2)). It warns that a knowingly false report is an offence (LCEN art. 6 VII).

## Who can report, and limits

1. A reporter gives an email address and confirms it through a link before the report enters the queue. This makes reports accountable and lets the custodian reply. Exception: reports of child sexual abuse material may be anonymous (DSA art. 16(2)(c)); they enter the queue at once.
2. Rate limits, like submissions ([threat model](threat-model.md#availability-and-abuse-at-scale)): at most 3 confirmed reports per email address per day, and 10 per keyed IP hash per day.
3. Keep one open review case per reporter per testimony. A repeat with new grounds creates a notice in that case and raises the case priority to the highest applicable reason; an urgent new reason still sends an immediate alert. A report after the earlier case closes opens a new case, so a newly disclosed secret or threat is not lost in an old no-action outcome.
4. Repeatedly unfounded reports may be noted for manual triage, but reporter history never lowers a report's reason-based priority, suppresses an urgent alert or changes a response deadline. A new report may describe a real emergency even if earlier reports were unfounded.
5. Counts never decide anything. Ten reports of one testimony are read as one item with ten notices, not as a vote, because counts are cheap to fake.

## What a report triggers

1. A [Notice](data-model/Notice.md) record is created and, where a usable reporter email contact is supplied, the reporter receives an automatic acknowledgement (DSA art. 16(4)). The acknowledgement and urgent alert use the [outbox](data-model/OutboxMessage.md); an anonymous report has no acknowledgement address.
2. The testimony enters the moderation queue at the report's priority, ahead of ordinary reviews of the same priority. Its current public revision, and any pending revisions, are reviewed against the reason given.
3. **The testimony stays up** while it is reviewed. A report does not hide it.
4. An urgent report alerts the custodian immediately. It never automatically hides content or opens a legal hold. The custodian uses the named hide or quarantine action after triage. The external alert remains necessary when the back office is unavailable.
5. The custodian is alerted at once for urgent reports, and by a daily summary otherwise. A sudden rise in reports also triggers an alert, since it usually means a campaign.

## Decisions and deadlines

1. Possible outcomes:
   - no action;
   - return the revision: keep a safe previous version, or hide the testimony as `awaiting-edit` until a correction is approved ([Revision](data-model/Revision.md), rule 6);
   - removal (moderator withdrawal), for content that editing cannot fix: the testimony is hidden at once and withdrawn when the review window has passed, unless the illegal-content protocol authorizes immediate disposal ([deferred effects](data-model/ModerationRecord.md#deferred-effects));
   - open or maintain a legal hold and report to the authorities, per the [illegal-content protocol](../operations/illegal-content.md).
2. Target deadlines, published with the publishing rules: urgent reports within 24 hours, high within 3 days, normal within 7 days, low within 30 days. Statutory deadlines, such as 24 hours for a removal order from the OCLCTIC, override these targets.
3. The reporter is told the outcome and how to seek redress (DSA art. 16(5)). The contributor receives a statement of reasons when their testimony is restricted (DSA art. 17). Neither learns the other's identity.
4. Either side can ask for a review of the decision within 30 days ([publishing rules](../legal/publishing-rules.md), "Asking for a review"). Registering the request opens an `appeal` case, which suspends a scheduled removal until the review concludes.

## Impersonation

1. A display name is given by the contributor and never verified. The methodology page, a discreet note on named testimonies ("name given by the contributor") and each edition's README say so, so that a citation cannot claim more.
2. During review, a display name that obviously belongs to a public figure or another recognizable real person is returned, asking the contributor to choose a pseudonym or anonymous mode. If the contributor says they are that person, the moderator may ask for a confirmation through a channel publicly tied to that person, such as an official site or a verified account. Ordinary names are not questioned.
3. A report from someone saying a testimony impersonates them is high priority. If the report is plausible, hide the testimony in `awaiting-edit` while the custodian checks. If the report is unfounded and no other correction is needed, the moderator may explicitly restore the approved version. This temporary hiding is not a legal hold.
4. An impersonation found after an edition was built is removed from hosted editions by a privacy revision, as for a withdrawal.
5. Using another person's identity to harm their honour or reputation may be an offence under French law (Code pénal art. 226-4-1, recollection, to verify), and attributing invented statements to a real person may be defamatory.
