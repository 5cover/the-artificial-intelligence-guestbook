# 0026. Cumulative editions, and a cutoff chosen for each rehearsal

Status: Accepted (2026-12-01)

Issue: #38

## Context

The specifications did not say whether an edition holds every testimony so far or only those of its own period, and the prototype builds cumulative editions. An edition's cutoff was also tied to the year in its identifier: an edition must be built after its cutoff, so that nothing can still be received into it, and the prototype applied that rule to rehearsals too. A 2026 rehearsal therefore could not be built before 1 January 2027. Finality is what a real edition needs, not a rehearsal.

## Decision

1. Editions are cumulative. Each edition holds every testimony eligible under the public access rule and received up to its cutoff, whatever its edition period. The edition period still says which time capsule a testimony first belongs to.
2. A build refuses to start while any testimony received up to its cutoff has a pending revision, not only those of the edition's own period.
3. A regular edition's cutoff is 31 December of the year in its identifier. It is not configurable.
4. A rehearsal's cutoff is given when it is built and may be any date before the build date. Its identifier uses the cutoff's year, for example `2026-rehearsal.1`.
5. Edition selection takes the cutoff as a parameter, so tests can build editions at any cutoff from testimonies with chosen `received_at` instants.
6. A rehearsal is a test run of the archive builder at an arbitrary cutoff, to check that it works correctly. It is never published, served, registered or cited, and it produces no Edition record. Its identifier exists only inside its own bag.

Where rehearsals run and what data they use are left to #47.

## Consequences

A reader needs only the latest edition to hold the whole archive, and each edition grows with the archive. The pending-review backlog that blocks a build covers every year, so post-publication edits of older testimonies must also be reviewed before each edition. Rehearsals can be run whenever the custodian is ready, without waiting for the calendar.
