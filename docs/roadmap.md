# Delivery roadmap

This is the delivery boundary, not a second decision queue or progress board. Accepted ADRs and specifications govern launch behavior; deferred capabilities become executable Project work only when their trigger is met. Privacy rights and safe operator actions are never deferred merely because their self-service UI is.

## Before public collection

- Finish the specification audit and resolve its remaining contradictions.
- Complete French and English legal text, DPIA and pre-launch review.
- Make the application reproducibly runnable and audit it against the settled contracts.
- Provide a private back office and written operator paths for moderation, privacy requests and recovery. No handwritten production SQL.
- Rehearse withdrawal during an edition build on invented data, restore after a hide or withdrawal, a first submitted candidate changed before publication after parent confirmation, and an under-16 correction using standing parent authorization.
- Launch with originals in any language, the French and English interface, simple discovery, `llms.txt`, immediate hiding and full withdrawal, and a verifiable edition builder.
- Run a private archive-builder rehearsal locally on invented data and validate its output before collection. It is not a hosted edition.

## Before the first hosted edition

- Complete and demonstrate the hosted edition release, restriction and privacy-revision path described in the [archive format](specs/archive-format.md#first-hosted-edition-readiness). Complete the written operator path for edition removal without handwritten production SQL.
- Keep the first major edition's 2027-12-31 cutoff and the constitutional requirement for at least one prior rehearsal. The first release is not a reason to delay live withdrawal, restore safety or the public withdrawal list.

The service may collect testimonies before it hosts an edition. Until then there are no public bulk edition downloads or independent public edition copies, and the hosted-release work remains to be completed rather than waived. Any rehearsal output containing real testimony remains a project-controlled copy subject to withdrawal and deletion.

## Deferred capabilities

Capability|Interim path|Reopen when
-|-|-
Hosted testimony translations|Preserve originals and language tags; explain when an original cannot be safely reviewed|Reader demand, language variety and review capacity justify translation; specify invalidation and erasure first
More self-service privacy controls, including a change of account email|Accept any request by email or the general privacy path, then use a tracked back-office action|Repeated requests make the manual path a bottleneck
Detached testimony after account closure|Keep account closure and testimony withdrawal explicit; handle exceptions through a privacy request|Contributors request preservation without an account and the verification path is ready
Language spans inside a testimony|Tag the testimony with its main language; other-language passages are read with its rules|Real testimonies contain enough other-language passages that their pronunciation matters. Candidate syntax is a bracketed span restricted to `lang`, such as Pandoc's `[text]{lang=en}`, which moves `body_format` away from plain CommonMark 0.31.2
Extra public metadata and filters|Use a few useful public fields and search|Real testimony volume and reader needs justify a field without disproportionate identification risk
Extra citation and quote tools|Permanent URL and plain-text citation|Reader demand justifies additional formats or deep links
Extra archive renderings and compression|One verified gzip BagIt package, JSON, text and offline HTML|Rehearsal size or reader needs justify PDF/A, xz, a whole-corpus copy or compression tuning
External-resource snapshots|Keep reference records with verified links and metadata|A concrete preservation need and a compatible redistribution licence justify copies
Extra abuse challenges|Email confirmation, one pending candidate per testimony, a daily limit on first submissions, a manual pause and pre-publication review|Observed abuse defeats those controls
Automated content signals|Every submission and edit is read before publication|Volume makes careful reading impractical and a maintained local library exists; signals inform reading and never replace it
Extra dashboard views|Small status summary plus external failure alerts|An incident exposes a concrete visibility gap

The [decision queue](proposals/README.md#deferred-decisions) retains choices that need a future owner decision. This roadmap tracks already-decided work and deliberate v1 exclusions.
