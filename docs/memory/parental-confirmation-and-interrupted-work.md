# Parental confirmation and interrupted work

For a new candidate requiring renewed parental confirmation, ask the contributor to re-enter the parent's address if the earlier request and address have already been deleted. Do not retain the old address only to make this rare case more convenient or to check that the addresses match. The owner selected this for candidate changes and expiry in the message beginning "1. Edit invalidates the parental consent anyway".

For unexpected ambiguous withdrawal failures, keep protective restrictions and let the custodian investigate rather than automatically guessing how to resume. A verified withdrawal cannot be cancelled; a legal hold is independent. The owner selected these outcomes in the same message, beginning "2. I would say 2.2" and "3. No cancellation".

Prefer safely reversible work before irreversible effects where safety permits, and send completion emails late. For workflows that need durable recovery, a current step identifies the action to inspect or execute, not proof it completed; the final state reports completion. The owner requested this convention in the message beginning "also it leaves an important principle". The [workflow note](../../findings/WORKFLOW_STAGES_AND_EFFECTS.md) explains the crash-boundary qualification.

Show the parent's withdrawal receipt on successful confirmation and attempt the receipt email after commit. Do not put the parent address or the raw withdrawal link in a durable retry queue; if the link is lost, use the mailbox verification path in [ADR 0042](../decisions/0042-parallel-parental-confirmation.md). The owner chose "2. 1." in the reply beginning "1. couldn't we perform the ordinary parenth auth flow?" to avoid extending the lifetime of the parent's address after confirmation.
