# 0026. Cumulative editions, and a cutoff chosen for each rehearsal

Issue: #38

## Context

The specifications must say whether an edition holds every testimony so far or only those of its own period. A regular edition's cutoff is tied to the year in its identifier: it is built after that cutoff, so that nothing can still be received into it. Finality is what a real edition needs, not a rehearsal, so a rehearsal may use an earlier cutoff.

## Decision

1. Editions are cumulative. Each edition holds every testimony eligible under the public access rule and received up to its cutoff, whatever its edition period. The edition period still says which time capsule a testimony first belongs to.
2. Edition contents and their snapshot instant are set by [ADR 0033](0033-freeze-editions-and-separate-privacy-corrections.md), under which a pending edit does not block a build.
3. A regular edition's cutoff is 31 December of the year in its identifier. It is not configurable.
4. A rehearsal's cutoff is given when it is built and may be any date before the build date. Its identifier uses the cutoff's year, for example `2026-rehearsal.1`.
5. Edition selection takes the cutoff as a parameter, so tests can build editions at any cutoff from testimonies with chosen `received_at` instants.
6. A rehearsal is a test run of the archive builder at an arbitrary cutoff, to check that it works correctly. It is never published, served, registered or cited, and it produces no Edition record. Its identifier exists only inside its own bag.

Where rehearsals run and what data they use are left to #47.

## Consequences

A reader needs only the latest edition to hold the cumulative public archive at its snapshot. Pending first submissions may enter a later edition after approval. Rehearsals can be run whenever the custodian is ready, without waiting for the calendar.
