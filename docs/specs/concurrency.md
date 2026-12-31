# Concurrency

Issue: none

Basis: [deletion lifecycle](deletion-lifecycle.md), [data model](data-model.md), [ADR 0039](../decisions/0039-staged-back-office-work.md), [ADR 0042](../decisions/0042-parallel-parental-confirmation.md), [ADR 0045](../decisions/0045-at-least-once-transactional-mail.md) and the [invariant registry](invariants.md).

Concurrent operations on different testimonies do not interact: they touch different rows. Conflicts arise only where two operations decide on the same row, or where they share a derived output.

## Principles

1. Rely on PostgreSQL primitives: row locks, unique and partial unique indexes, transactions and `SKIP LOCKED` for claims. Do not add application mutexes or advisory-lock schemes. They do not hold across a second process or a restore.
2. Serialize only where two operations decide on the same row.
3. Use a snapshot only where one consistent read across many rows is needed.

## Lock order

Within the lifecycle, every operation that locks more than one row takes the locks in this order: account, testimony, withdrawal request, revision, consent record, parental request, moderation record, operator case, outbox message, edition gate. An operation reads the rows it decides on after taking their locks, and refuses a stale decision.

A public ID is allocated from a database sequence inside the publication transaction. Gaps are allowed ([identifiers](identifiers.md#public-id-syntax)), so the sequence needs no lock.

## Conflicts and their resolution

1. Two withdrawal requests for one testimony. A partial unique index allows at most one open withdrawal request per testimony. A second request receives the open one.
2. A withdrawal racing a moderation decision, an approval or an edit. Each takes the testimony lock first, then re-reads the state. The later operation sees the committed result and acts on it or refuses.
3. Parental confirmation racing approval, a newer candidate or expiry. The testimony lock orders the operations; each re-reads the current candidate and applicable confirmation after locking. Approval before required confirmation refuses without changing state; confirmation never publishes. A stale or expired confirmation refuses. Only an approval after valid confirmation can install the current candidate ([ADR 0042](../decisions/0042-parallel-parental-confirmation.md)).
4. Withdrawals of different testimonies. No shared row, so no conflict. The published withdrawal list is produced from the table after commit, and no two processes write it.
5. Edition release and disabling. Both take the edition's gate row. Release re-checks restrictions under that lock, so a restriction committed before release prevents the release ([ADR 0033](../decisions/0033-freeze-editions-and-separate-privacy-corrections.md)).
6. Daily job. It selects candidates without locks, then takes each row's lock and re-checks the condition before acting. A repeated run finds nothing left to do.
7. Outbox sending. Only one attempt may process a given notice at a time. An interrupted or uncertain send remains unresolved for custodian investigation; it is not automatically reclaimed. Before any manual resend, ensure the earlier attempt cannot continue ([ADR 0045](../decisions/0045-at-least-once-transactional-mail.md)).
8. Back-office work. Each confirmed action is its own operation with its own locks ([ADR 0039](../decisions/0039-staged-back-office-work.md)). A decision on a candidate that has been superseded is refused as stale.
9. Recovery log writes. The selected storage and write method must preserve each required typed record under concurrent writers and uncertain outcomes, and must not expose an allocation or acknowledge a protected action before its record is durable. Restore does not depend on the application database surviving ([deletion lifecycle](deletion-lifecycle.md#backups)).

## Isolation levels

1. Lifecycle operations run at the default `READ COMMITTED`, with `SELECT ... FOR UPDATE` on the rows they decide on.
2. The edition freeze and any report that needs one consistent view run in a `REPEATABLE READ` read-only transaction, so that the eligibility and membership they read come from one snapshot.
3. `SERIALIZABLE` is not used. The lock order and the unique indexes cover the conflicts, and `SERIALIZABLE` would need retry logic in every operation.

## Deadlocks

The lock order prevents deadlocks between lifecycle operations. A deadlock that PostgreSQL reports is a defect in an operation's lock order. It is not retried silently; the test that exposes it is fixed.

## Tests

1. Each conflict above has a two-connection test that runs both orders.
2. Lock-order tests run simultaneous operations with fault injection between their lock acquisitions.
3. The invariants that these tests cover are cited by ID ([invariant registry](invariants.md)): I2, I9, I25 and I13.
