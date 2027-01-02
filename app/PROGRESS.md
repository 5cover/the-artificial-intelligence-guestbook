# Guestbook implementation progress

This is an implementation checkpoint, not a launch-readiness declaration. The specifications and accepted decisions remain authoritative; the [active reconciliation stack](../findings/back-on-track/RECONCILIATION_PROGRESS.md) records current structural work and its blockers.

## Implemented

- **Accounts and submission:** email-link sign-in, session handling, rate limits, a 16-or-over first-submission form, and editing of a never-published submission. Submission records a revision, consent and identification evidence. The former legal-review flags and stored text-version labels were removed at the owner's request. See [account views](accounts/views.py), [submission views](accounts/submission_views.py) and [domain operations](core/operations.py).
- **Publication domain:** operations model moderator approval, parental authorization of an exact revision, installation of an eligible baseline, contributor hiding and edit replacement. The publication operation accepts a recovery reservation callback. These operations are not all connected to the public and moderator interfaces; their existence is not an end-to-end publication workflow. See [domain operations](core/operations.py).
- **Moderation:** the private interface includes moderator authentication, candidate inspection, staged return and refusal actions, and a report case view. Domain operations include holds, scheduled refusal and appeals. Some important moderator actions remain unavailable in the interface. See [back-office views](backoffice/views.py) and [moderation operations](core/moderation.py).
- **Public reading:** public testimony pages, JSON endpoints, a metadata index, withdrawal responses, browsing and search use a public projection. Rendering uses CommonMark and sanitization. The neutral testimony URL preserves the required unavailable and withdrawn statuses. See [public views](archive_service/views.py), [projection](archive_service/projection.py) and [rendering](archive_service/rendering.py).
- **Reports and notifications:** report intake supports email confirmation and the anonymous child sexual abuse material exception, groups confirmed reports into cases, applies limits and queues notification intents. Urgent alerts are attempted after the report commits. Provider delivery is not established by the local tests. See [report operations](reports/operations.py) and [notification delivery](notifications/service.py).
- **Privacy and recovery building blocks:** request and verification operations, edition blocking, full-testimony erasure and account-closure operations, independent journal preparation and confirmation, and limited restore replay are present. Verification has a journal adapter. The contributor-facing confirmation and erasure workflow is not complete. See [privacy operations](privacy_service/operations.py), [recovery privacy adapter](recovery_service/privacy.py) and [recovery notes](recovery_service/README.md).
- **Editions:** private capture and membership, schema validation, unsigned BagIt construction and derivation of a privacy revision from a frozen snapshot are implemented as building blocks. They do not alone authorize or publish a complete edition. See [capture](archive_service/capture.py), [bag construction](archive_service/bag.py) and [privacy revision](archive_service/revision.py).
- **Retention:** an identification-evidence expiry command and some daily cleanup exist. The daily retention command explicitly reports that the complete schedule is not implemented. See [identification expiry](core/identification_retention.py) and [daily retention](accounts/management/commands/run_daily_retention.py).

## Outstanding

- Connect and verify the full publication and moderation workflows, including both authorities for under-16 submissions, parent receipt and withdrawal, publication reservations, approval, hiding and quarantine. Parental submissions and confirmations, published edits, and several moderator actions currently return unavailable or are not exposed.
- Complete contributor withdrawal and account closure end to end, including verification, durable recovery evidence, legal-hold handling, hosted-edition correction and completion communication. The privacy request and confirmation endpoints are currently closed to execution.
- Complete the edition lifecycle: authorize corrections, build and verify all derived materials, sign and activate releases, remove superseded hosted copies, and record and recover release receipts. A snapshot revision or locally valid bag is not evidence that these steps happened.
- Complete recovery for narrower corrections and secret purges, recovery-case adjudication, independent anchor custody and rotation, hosted-artifact reconciliation and a complete safe reopening procedure. The daily-backup window can lose identification evidence for a post-snapshot contribution; its acceptability and recovery implications remain unresolved. The [recovery notes](recovery_service/README.md) state the current boundaries.
- Implement the rest of the retention schedule, operational scheduling, report outcomes and redress, notification follow-up, and other launch requirements in the specifications. This list is a handoff, not an exhaustive specification audit.
- Complete the actual legal review and public legal texts, deployment configuration, database-role checks, object-storage verification and a real isolated restore drill. Local mocks and isolated PostgreSQL tests do not establish external provider behavior or operational readiness.

## Known defects and concerns

- **Localization design:** views and templates branch explicitly on `fr` and `en`, and some forms maintain their own translation mappings. This is inconsistent with Django's normal gettext-based localization and makes a third interface language costly. The owner identified this as a maintainability problem; review the localization approach across the application, not only one view.
- **Architectural complexity:** the owner questioned whether the implementation contains additional unnecessary gates, labels and complexity. The deleted legal-review flags and hardcoded legal-text versions were examples. The code has not yet had a systematic simplicity and architecture review; passing tests does not answer that concern.
- **Unsafe appearance of completeness:** 16-or-over first submissions can now be accepted even though subsequent publication and privacy workflows are incomplete. Do not interpret that reachable form as evidence that the application is ready to operate publicly.
- **Database baseline:** the local prototype database is disposable and uses a fresh migration baseline. The baseline does not provide an upgrade path for databases with the previous prototype migration history; deployment with persistent data requires its own rehearsal and cutover plan. See the [database baseline findings](../findings/components/migration-inventory.md).
- **Legal copy:** the current submission privacy template identifies itself as an incomplete draft. Removing runtime legal-review flags did not complete or review that text.

## Verification

`uv run --locked --env-file .env pytest -x --tb=short -q --disable-warnings` exited 0 on a fresh isolated PostgreSQL test database: 389 passed. Ruff lint and format checks, mypy, and Django's `makemigrations --check --dry-run` also exited 0. These checks do not prove the design is coherent or verify deployed infrastructure and external services.

## Next steps

1. Follow the [active reconciliation stack](../findings/back-on-track/RECONCILIATION_PROGRESS.md) to establish the structural baseline and component handoffs.
2. Review and complete components against stable contracts and specifications, including their failure and concurrency behavior.
3. Work through the remaining launch requirements and operational verification, including the legal review.
