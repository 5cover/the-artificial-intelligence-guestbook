# Back-office component assessment

{read: docs/specs/back-office.md, docs/decisions/0039-staged-back-office-work.md, docs/decisions/0040-moderator-sign-in-without-email.md, app/backoffice/} Scope: independent review of the private back office and the domain operations it invokes, not an assessment of all lifecycle services or production deployment. This is a nonbinding assessment. Requirements come from the binding documents, not the implementation.

## Actual contract and boundaries

{read: app/backoffice/private_urls.py, app/backoffice/views.py, app/backoffice/workbench.py, app/core/moderation.py} The private URL configuration exposes sign-in, sign-out, a queue, candidate and scheduled-decision pages, a tray, and a report case page. An authenticated moderator can stage return, deferred refusal, review-request registration, or cancellation and apply or discard one staged action at a time. The tray stores exact IDs and entered references in the server-side session; it does not itself mutate domain records. Each apply delegates to a named operation with its own atomic transaction. Return and refusal recheck the current revision under the testimony lock and atomically create the decision, state changes where applicable, and pending notification. Appeal and cancellation likewise delegate to domain transactions. External delivery and erasure are not asserted as complete.

{read: app/backoffice/authentication.py, app/backoffice/models.py, app/backoffice/settings.py, app/guestbook/urls.py} Authentication is independent of contributor sessions: a moderator name and time-based one-time password (TOTP), or one-use recovery code, produce a private database session. Credential rows are locked while consuming a code, and active status and session version are checked again on private requests. Five failures temporarily lock a named account. Production settings require a distinct signing key and database role; the public URL configuration does not include private routes. The separate listener's loopback binding, actual database grants and SSH-only reachability are deployment obligations, not established by these settings alone.

## Findings

### Workbench does not implement the required operational surface

{read: docs/specs/back-office.md, docs/decisions/0039-staged-back-office-work.md, app/backoffice/urls.py, app/backoffice/views.py, app/backoffice/forms.py, app/backoffice/templates/backoffice/queue.html} The queue is three lists of reports, revisions and scheduled decisions, not five case-card split-view tabs. It omits many cases and their merged histories, deadlines, waiting times and late warnings, and does not apply the global priority ordering. Scheduled items are not the daily job's full scheduled query. Candidate review does not display linked reports or history. Awaiting contributor, awaiting parent and history views are absent. An urgent report can be displayed but cannot be decided or closed in this interface. The forms offer no approval, quarantine, hide, restriction, purge, intake controls, access export, privacy or edition workflows. These omissions prevent the custodian from performing the contract and finding priority work; the queue itself explicitly says some protective actions are unavailable. The specification remains binding even where dependencies are unfinished.

### Staging is per-item only and result/history handling is incomplete

{read: docs/specs/back-office.md, app/backoffice/templates/backoffice/tray.html, app/backoffice/views.py, app/backoffice/workbench.py} There is no apply-tray confirmation: each item has its own apply button. The tray names action, target IDs and reason but does not state each action's public effect. Results are transient strings on the tray, not a durable completed/pending/failed screen with a meaningful current step and follow-up. An `OperationRefused` remains staged and is shown as not applied, but no failed case event is created by the view. Unexpected errors are not translated into a case-visible outcome. This does not satisfy the required end-of-session review or recovery visibility; lack of a global transaction is correct, not the problem.

### Case-event schema does not establish invariant I26

{read: docs/specs/invariants.md, docs/specs/data-model/OperatorCase.md, app/core/models.py, app/core/moderation.py, app/backoffice/forms.py} I26 requires history to separate attempts from completions and copy no content. `CaseEvent` has an outcome field but no database constraint restricting its values or requiring an actor or job name. The two event-producing operations in the reviewed application accept free-text references and persist them as `rule_or_request`, without checking that they are content-free. A moderator can therefore enter testimony or a secret as a reference. There is no reviewed case history UI, and `rg` found no I26 citation or case-event tests in `app`. The existence of structured fields alone does not establish the no-content contract; absence of automated enforcement also does not prove a specific secret was copied.

### Lock order conflicts with the concurrency specification

{read: docs/specs/concurrency.md, app/core/moderation.py} Return, refusal, appeal and cancellation take the shared `EditionGate` row lock before the testimony lock, whereas the required order puts the edition gate last and says independent testimonies do not interact. This shared gate serializes these operations across testimonies and can participate in a lock-order cycle with a path that follows the specification. A deadlock is a possible consequence, not one observed in this review. The domain service owns this boundary, so changing only the view would not address it.

### Production access remains unverified

{read: docs/procedures/operate-back-office.md, docs/procedures/configure-database-roles.md, app/backoffice/management/commands/check_moderator_boundary.py, app/backoffice/settings.py} The procedure is explicitly draft and requires a tested listener and recovery access. The role-boundary command checks effective table and column privileges for configured public roles, but this review did not execute it against production roles or inspect a real listener or firewall. Private settings inherit secure-cookie settings while the documented SSH-forwarded URL uses HTTP loopback; browser interoperability for the actual deployment has not been tested. Do not treat unit tests or private URL separation as proof of the network and database boundary.

## Tests and limitations

{verified: uv run --locked --env-file .env pytest app/backoffice/tests -q, exit 0} The bounded suite passed 13 tests in 3.79 seconds. It covers one-use and concurrent TOTP, recovery code consumption, lockout, session revocation, basic settings separation, sign-in CSRF, private-session storage, held-content queue exclusion, staging and applying a return, stale candidate refusal and an appeal. These tests do not establish production network isolation, effective deployed database grants, browser operation over the tunnel, the full operator contract, actual recovery, all action paths or concurrency lock order.

{verified: gh project item-list 23 --owner 5cover --limit 100 --format json, exit 0} The public Project lists prototype audit issue #48 as In Progress. The query was limited to 100 items; board progress is not a source of requirements.

## Provisional freeze readiness

{inferred: workbench and staging gaps read above; bounded tests verified above; deployment unverified above} Not ready to freeze as a complete back-office implementation. The authentication and per-operation staging mechanisms are useful bounded foundations, but the missing operational surface, I26 evidence gap, lock-order conflict and unverified deployment boundaries remain material. No runtime changes are made or authorized by this assessment.
