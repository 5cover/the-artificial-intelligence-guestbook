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
