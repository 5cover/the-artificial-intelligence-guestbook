# Field policy notation

The data model uses a `Policy` column instead of `Class`. A policy kind identifies the common obligations, and a shared or entity-local explanation supplies the rules and any exceptions. The model may reuse named durations without assuming that equal durations imply the same trigger, purpose or access. The owner selected this direction in the message beginning "for Expiry/retention, i think we should define named durations profiles" and described the notation as "each policy class defines what must be explained alongside" it.

The profile design is good enough to use without searching for an optimum. Preserve the ability to simplify arbitrary differences instead of encoding each difference as an exception. Publishability is a useful possible property, not a legacy class that must be preserved unchanged; this follows the owner's messages beginning "yes, thought we don't need to keep public" and "we could unify the expiry rules and roles".

Duration names describe their purpose, not the numerical value spelled out. The owner clarified: "for the named durations i meant they should be named semantically, not literally a duration in words". Equal values need not share a name when their purposes and reasons to change differ.
