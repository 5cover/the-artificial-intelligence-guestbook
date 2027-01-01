"""Reconcile allocation floors during an isolated, offline restore."""

from django.db import connection, transaction

from recovery_service.journal import RecoveryRecord, reconcile_records


def restore_allocation_floors(records: list[RecoveryRecord]) -> None:
    """Advance durable floors from a complete, authenticated current inventory.

    This is not a restore or a permission to reopen the service. The caller must
    first verify independent inventory, recover all required records and isolate
    the service. Ambiguous erasures or restrictions stop reconciliation before
    any database writes. The sequence changes are nontransactional; a later SQL
    failure may advance a floor unnecessarily but can never lower it.
    """
    if not records:
        raise ValueError("a verified nonempty journal inventory is required")
    resolved = reconcile_records(records)
    highest_order = max(record.order for record in resolved)
    highest_public_id = max((record.public_id or 0 for record in resolved), default=0)
    revision_floors: dict[int, int] = {}
    for record in resolved:
        if record.kind == "reservation" and record.revision_number is not None:
            assert record.testimony_id is not None
            revision_floors[record.testimony_id] = max(
                revision_floors.get(record.testimony_id, 0), record.revision_number
            )
    internal_floors = {
        "core_testimony": max(
            (record.testimony_id or 0 for record in resolved), default=0
        ),
        "core_revision": max(
            (record.revision_id or 0 for record in resolved), default=0
        ),
        "core_account": max((record.account_id or 0 for record in resolved), default=0),
        "privacy_service_withdrawalrequest": max(
            (record.request_id or 0 for record in resolved), default=0
        ),
    }
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(%s, %s)", [1196773963, 1])
            cursor.execute(
                "select setval('recovery_journal_order_seq', "
                "greatest((select last_value from recovery_journal_order_seq), %s), true)",
                [highest_order],
            )
            if highest_public_id:
                cursor.execute(
                    "select setval('recovery_public_id_seq', "
                    "greatest((select last_value from recovery_public_id_seq), %s), true)",
                    [highest_public_id],
                )
            for table, floor in internal_floors.items():
                if floor:
                    cursor.execute("select pg_get_serial_sequence(%s, 'id')", [table])
                    sequence_row = cursor.fetchone()
                    if sequence_row is None or sequence_row[0] is None:
                        raise ValueError("missing internal locator sequence")
                    sequence = str(sequence_row[0])
                    cursor.execute(
                        "select setval(%s::regclass, greatest(nextval(%s::regclass), %s), true)",
                        [sequence, sequence, floor],
                    )
            for testimony_id, revision_floor in revision_floors.items():
                cursor.execute(
                    "insert into recovery_revision_floor (testimony_id, revision_floor) "
                    "values (%s, %s) on conflict (testimony_id) do update set "
                    "revision_floor = greatest(recovery_revision_floor.revision_floor, excluded.revision_floor)",
                    [testimony_id, revision_floor],
                )


def restore_parental_edition_restrictions(records: list[RecoveryRecord]) -> set[str]:
    """Block exact editions named in confirmed parental-edition restrictions.

    Call only during isolated restore after loading a verified current inventory.
    Missing edition registry rows fail closed instead of allowing a later registry
    reconstruction to publish an unblocked package. Other restrictions, erasures,
    release receipts and public access remain the caller's separate responsibility.
    This operation is idempotent and never changes a later edition revision.
    """
    from privacy_service.models import EditionGate, EditionRelease

    if not records:
        raise ValueError("a verified nonempty journal inventory is required")
    resolved = reconcile_records(records)
    targets = {
        edition_id
        for record in resolved
        if record.kind == "restriction" and record.scope == "parental-editions-only"
        for edition_id in record.edition_ids
    }
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        releases = EditionRelease.objects.select_for_update().filter(
            edition_id__in=targets
        )
        found = set(releases.values_list("edition_id", flat=True))
        if found != targets:
            raise ValueError("restricted edition absent from restored registry")
        releases.exclude(state="superseded").update(state="blocked")
    return targets


def contain_recovered_restrictions(records: list[RecoveryRecord]) -> set[str]:
    """Contain exact recovered restrictions and record cases for reconciliation.

    This is not replay of the underlying withdrawal or proof of its commitment.
    Prepared-only evidence also receives protection. The service must stay offline
    while any recovery case is unresolved or other required replay is incomplete.
    A testimony hide is installed only on its recorded baseline; account closure
    also protects any testimony linked to the restored account. An already-hidden
    testimony or already-restricted account is not claimed as this case's change.
    """
    from dataclasses import replace

    from core.models import Account, Testimony
    from privacy_service.models import EditionGate, EditionRelease
    from recovery_service.models import RecoveryCase

    if not records:
        raise ValueError("a verified nonempty journal inventory is required")
    by_operation: dict[object, dict[str, RecoveryRecord]] = {}
    positions: dict[int, object] = {}
    for record in records:
        prior_operation = positions.setdefault(record.order, record.operation_id)
        if prior_operation != record.operation_id:
            raise ValueError("recovery ordering collision")
        stages = by_operation.setdefault(record.operation_id, {})
        previous = stages.setdefault(record.stage, record)
        if previous != record:
            raise ValueError("conflicting recovery evidence")
    pending: list[tuple[RecoveryRecord, bool]] = []
    for stages in by_operation.values():
        prepared, committed = stages.get("prepared"), stages.get("committed")
        if prepared is not None and committed is not None:
            if replace(committed, stage="prepared") != prepared:
                raise ValueError("commit target differs from preparation")
        evidence = prepared if prepared is not None else committed
        assert evidence is not None
        if evidence.kind == "restriction":
            pending.append((evidence, prepared is not None and committed is not None))
    missing: set[str] = set()
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        for record, committed_evidence in sorted(
            pending, key=lambda item: item[0].order
        ):
            case, created = RecoveryCase.objects.select_for_update().get_or_create(
                operation_id=record.operation_id,
                defaults={
                    "order": record.order,
                    "scope": record.scope,
                    "testimony_id": record.testimony_id,
                    "revision_id": record.revision_id,
                    "account_id": record.account_id,
                    "request_id": record.request_id,
                    "edition_ids": list(record.edition_ids),
                    "committed_evidence": committed_evidence,
                },
            )
            if not created:
                if (
                    case.order != record.order
                    or case.scope != record.scope
                    or case.testimony_id != record.testimony_id
                    or case.revision_id != record.revision_id
                    or case.account_id != record.account_id
                    or case.request_id != record.request_id
                    or case.edition_ids != list(record.edition_ids)
                ):
                    raise ValueError("recovery case conflicts with journal")
                if case.resolved_at is not None:
                    if case.committed_evidence != committed_evidence:
                        raise ValueError("resolved case received new evidence")
                    continue
                case.committed_evidence = committed_evidence
            account = None
            if record.scope == "account" and record.account_id is not None:
                account = (
                    Account.objects.select_for_update()
                    .filter(pk=record.account_id)
                    .first()
                )
                if account is not None and not account.restricted:
                    account.restricted = True
                    account.save(update_fields=["restricted"])
                    case.installed_account_restriction = True
            testimony = None
            if record.testimony_id is not None:
                testimony = (
                    Testimony.objects.select_for_update()
                    .filter(pk=record.testimony_id)
                    .first()
                )
            elif account is not None:
                testimony = (
                    Testimony.objects.select_for_update()
                    .filter(account=account)
                    .first()
                )
            matching_baseline = testimony is not None and (
                (record.scope == "account" and record.testimony_id is None)
                or testimony.archived_revision_id == record.revision_id
            )
            if (
                record.scope != "parental-editions-only"
                and matching_baseline
                and testimony is not None
                and testimony.archived_revision_id is not None
                and testimony.contributor_hiding is None
            ):
                testimony.contributor_hiding = "manual"
                testimony.save(update_fields=["contributor_hiding"])
                case.installed_hiding = True
            if record.scope == "account" and testimony is not None:
                EditionRelease.objects.filter(membership__testimony=testimony).exclude(
                    state="superseded"
                ).update(state="blocked")
            editions = EditionRelease.objects.select_for_update().filter(
                edition_id__in=record.edition_ids
            )
            found = set(editions.values_list("edition_id", flat=True))
            missing_editions = set(record.edition_ids) - found
            missing.update(missing_editions)
            case.missing_edition_ids = sorted(missing_editions)
            editions.exclude(state="superseded").update(state="blocked")
            case.save()
    return missing


def require_resolved_recovery_cases() -> None:
    """Reject reopening while recovered restrictions lack custodian review.

    This is one necessary gate, not evidence that journal completeness, erasure
    replay, hosted artifacts or any other recovery requirement has succeeded.
    """
    from recovery_service.models import RecoveryCase

    if RecoveryCase.objects.filter(resolved_at__isnull=True).exists():
        raise ValueError("unresolved recovery cases prevent reopening")


def stage_never_published_erasures(records: list[RecoveryRecord]) -> dict[str, str]:
    """Record committed private erasures for manual offline reconciliation.

    Call only after independently loading and authenticating the complete current
    inventory, with the service isolated. Prepared-only evidence rejects the
    inventory before any writes. Matching locators are not proof that the restored
    row is the erased submission or authority to delete it. No content or
    testimony rows are changed and no tombstone is created. The returned status
    describes only the restored locators; every new case remains unresolved.
    """
    from core.models import Revision, Testimony
    from recovery_service.models import RecoveryCase

    if not records:
        raise ValueError("a verified nonempty journal inventory is required")
    resolved = reconcile_records(records)
    erasures = [
        record
        for record in resolved
        if record.kind == "erasure" and record.scope == "never-published"
    ]
    statuses: dict[str, str] = {}
    with transaction.atomic():
        for record in erasures:
            assert record.testimony_id is not None
            assert record.revision_id is not None
            assert record.account_id is not None
            testimony = Testimony.objects.filter(pk=record.testimony_id).first()
            if testimony is None:
                status = "missing"
            elif testimony.active_legal_hold_id is not None:
                status = "held"
            elif (
                testimony.account_id != record.account_id
                or testimony.public_id is not None
                or testimony.state != "submitted"
                or not Revision.objects.filter(
                    pk=record.revision_id, testimony_id=record.testimony_id
                ).exists()
            ):
                status = "mismatch"
            else:
                status = "matching-locators"
            expected = {
                "order": record.order,
                "scope": "erasure-never-published",
                "testimony_id": record.testimony_id,
                "revision_id": record.revision_id,
                "account_id": record.account_id,
                "request_id": None,
                "committed_evidence": True,
            }
            case, created = RecoveryCase.objects.get_or_create(
                operation_id=record.operation_id, defaults=expected
            )
            if not created and any(
                getattr(case, name) != value for name, value in expected.items()
            ):
                raise ValueError("recovery case conflicts with erasure evidence")
            statuses[str(record.operation_id)] = status
    return statuses


def replay_completed_testimony_withdrawals(records: list[RecoveryRecord]) -> set[int]:
    """Replay established full-testimony erasures against an isolated restore.

    Call only after independently loading and authenticating the complete current
    journal. A preparation without matching confirmation blocks all replay.
    Exact public identity must match, and an active legal hold is never lifted.
    The journal's event time is preserved for deletion evidence and tombstones.
    Missing testimony rows become content-free tombstones; no contributor data is
    invented. Recovery cases remain unresolved because this operation does not
    complete hosted edition correction, notification, or custodian review.
    """
    from datetime import datetime

    from core.identification import record_identification
    from core.models import Testimony
    from privacy_service.models import EditionGate, EditionRelease
    from privacy_service.operations import _erase_published_payload
    from recovery_service.models import RecoveryCase

    if not records:
        raise ValueError("a verified nonempty journal inventory is required")
    resolved = reconcile_records(records)
    erasures = [
        record
        for record in resolved
        if record.kind == "erasure" and record.scope == "testimony"
    ]
    if any(
        record.kind == "erasure" and record.scope not in {"testimony", "account"}
        for record in resolved
    ):
        raise ValueError("unsupported erasure scope")
    for record in erasures:
        if (
            record.scope != "testimony"
            or record.testimony_id is None
            or record.revision_id is None
            or record.account_id is None
            or record.public_id is None
            or record.request_id is None
            or record.effective_at is None
        ):
            raise ValueError("unsupported or incomplete erasure evidence")
    restore_allocation_floors(records)
    applied: set[int] = set()
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        for record in erasures:
            assert record.testimony_id is not None
            assert record.public_id is not None
            assert record.effective_at is not None
            at = datetime.fromisoformat(record.effective_at)
            testimony = (
                Testimony.objects.select_for_update()
                .filter(pk=record.testimony_id)
                .first()
            )
            if testimony is None:
                if Testimony.objects.filter(public_id=str(record.public_id)).exists():
                    raise ValueError("erasure public ID belongs to another testimony")
                testimony = Testimony.objects.create(
                    pk=record.testimony_id,
                    public_id=str(record.public_id),
                    state="withdrawn",
                    withdrawn_at=at,
                )
            elif testimony.public_id != str(record.public_id):
                raise ValueError("erasure target public ID does not match")
            elif testimony.state == "withdrawn":
                if testimony.withdrawn_at != at:
                    raise ValueError(
                        "withdrawal evidence conflicts with existing tombstone"
                    )
            else:
                if testimony.active_legal_hold_id is not None:
                    raise ValueError("legal hold prevents erasure replay")
                if (
                    testimony.account_id != record.account_id
                    or testimony.account is None
                ):
                    raise ValueError("erasure target account does not match")
                if testimony.state not in {"published", "awaiting-edit"}:
                    raise ValueError("erasure target state is not replayable")
                EditionRelease.objects.filter(membership__testimony=testimony).exclude(
                    state="superseded"
                ).update(state="blocked")
                address = testimony.account.email
                _erase_published_payload(testimony, at)
                record_identification("delete", address, at)
            case, created = RecoveryCase.objects.get_or_create(
                operation_id=record.operation_id,
                defaults={
                    "order": record.order,
                    "scope": "erasure-testimony",
                    "testimony_id": record.testimony_id,
                    "revision_id": record.revision_id,
                    "account_id": record.account_id,
                    "request_id": record.request_id,
                    "committed_evidence": True,
                },
            )
            if not created and (
                case.scope != "erasure-testimony"
                or case.order != record.order
                or case.testimony_id != record.testimony_id
                or case.revision_id != record.revision_id
                or case.account_id != record.account_id
                or case.request_id != record.request_id
                or not case.committed_evidence
            ):
                raise ValueError("recovery case conflicts with erasure evidence")
            applied.add(record.testimony_id)
    return applied


def replay_completed_account_closures(records: list[RecoveryRecord]) -> set[int]:
    """Replay confirmed account closures against an isolated restored snapshot.

    This must run after earlier completed testimony withdrawals are reconciled.
    Missing or mismatched account/testimony history, a legal hold, uncertain
    journal evidence or missing exact event time fails closed. A restored account
    is erased with the same helper as ordinary closure, preserving the original
    evidence clock. Accounts absent from the snapshot cannot supply lost LCEN
    identification data; that accepted daily-backup gap remains a legal-review
    question. Every replay leaves a case open for hosted artifacts and review.
    """
    from datetime import datetime

    from core.models import Account, Testimony
    from privacy_service.models import EditionGate, EditionRelease
    from privacy_service.operations import _erase_account_payload
    from recovery_service.models import RecoveryCase

    if not records:
        raise ValueError("a verified nonempty journal inventory is required")
    resolved = reconcile_records(records)
    closures = [
        record
        for record in resolved
        if record.kind == "erasure" and record.scope == "account"
    ]
    for record in closures:
        if (
            record.account_id is None
            or record.request_id is None
            or record.effective_at is None
            or (
                record.testimony_id is None
                and (record.revision_id is not None or record.public_id is not None)
            )
            or (record.testimony_id is not None and record.revision_id is None)
        ):
            raise ValueError("unsupported or incomplete account closure evidence")
    restore_allocation_floors(records)
    applied: set[int] = set()
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        for record in closures:
            assert record.account_id is not None
            assert record.effective_at is not None
            at = datetime.fromisoformat(record.effective_at)
            account = (
                Account.objects.select_for_update().filter(pk=record.account_id).first()
            )
            linked = (
                Testimony.objects.select_for_update().filter(account=account).first()
                if account is not None
                else None
            )
            if linked is not None and linked.pk != record.testimony_id:
                raise ValueError("restored account testimony history is unresolved")
            if linked is not None:
                if linked.active_legal_hold_id is not None:
                    raise ValueError("legal hold prevents account closure replay")
                if linked.public_id != (
                    str(record.public_id) if record.public_id is not None else None
                ):
                    raise ValueError(
                        "account closure testimony identity does not match"
                    )
                EditionRelease.objects.filter(membership__testimony=linked).exclude(
                    state="superseded"
                ).update(state="blocked")
            if account is not None:
                if account.created_at > at:
                    raise ValueError(
                        "restored account history conflicts with closure evidence"
                    )
                account.has_contributed = (
                    account.has_contributed or record.testimony_id is not None
                )
                _erase_account_payload(account, linked, at)
            if (
                linked is None
                and record.testimony_id is not None
                and record.public_id is not None
            ):
                testimony = (
                    Testimony.objects.select_for_update()
                    .filter(pk=record.testimony_id)
                    .first()
                )
                if testimony is None:
                    if Testimony.objects.filter(
                        public_id=str(record.public_id)
                    ).exists():
                        raise ValueError(
                            "closure public ID belongs to another testimony"
                        )
                    Testimony.objects.create(
                        pk=record.testimony_id,
                        public_id=str(record.public_id),
                        state="withdrawn",
                        withdrawn_at=at,
                    )
                elif testimony.state != "withdrawn" or testimony.public_id != str(
                    record.public_id
                ):
                    raise ValueError("closure testimony has unresolved restored state")
            case, created = RecoveryCase.objects.get_or_create(
                operation_id=record.operation_id,
                defaults={
                    "order": record.order,
                    "scope": "erasure-account",
                    "testimony_id": record.testimony_id,
                    "revision_id": record.revision_id,
                    "account_id": record.account_id,
                    "request_id": record.request_id,
                    "committed_evidence": True,
                },
            )
            if not created and (
                case.scope != "erasure-account"
                or case.order != record.order
                or case.testimony_id != record.testimony_id
                or case.revision_id != record.revision_id
                or case.account_id != record.account_id
                or case.request_id != record.request_id
                or not case.committed_evidence
            ):
                raise ValueError(
                    "recovery case conflicts with account closure evidence"
                )
            applied.add(record.account_id)
    return applied
