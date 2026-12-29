# Derived data-model values

Compute a testimony's public revision from its retained approved baseline and lifecycle state, its edition period from the UTC receipt year, and a published edition's cutoff from its identifier. Derived fields cannot be written independently; the implementation chooses the mechanism. Preserve the existing public and archive outputs. Keep the account's explicit active/restricted state as part of the lifecycle pattern.

Why: the owner's message beginning "check if the the public_revision and archive_revision can both be removed" approved the simplifications other than account state and asked that computed values be specified without prescribing the implementation. The question of removing the remaining baseline depends on the revision lifecycle investigation, not on this acceptance.
