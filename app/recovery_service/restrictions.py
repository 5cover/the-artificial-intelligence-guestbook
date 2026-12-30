"""Prepare exact protective restrictions before their database transaction commits."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from django.db import connection, transaction

from recovery_service.journal import ObjectWriter, RecoveryRecord, append_record


@dataclass(frozen=True)
class RestrictionTarget:
    """The specific baseline and hosted editions a protective act may affect."""

    testimony_id: int | None
    revision_id: int | None
    request_id: int | None
    scope: Literal["testimony", "account", "parental-editions-only"]
    edition_ids: tuple[str, ...] = ()
    account_id: int | None = None


@dataclass(frozen=True)
class RecoveryRestrictions:
    client: ObjectWriter
    bucket: str
    recipient: str
    authentication_key: bytes = field(repr=False)

    def prepare(self, target: RestrictionTarget) -> None:
        """Prepare while locked; confirm only after the actual outer commit.

        The caller owns authorization, exact-target selection and the relevant
        testimony and edition locks. The transaction-scoped journal lock orders
        the instruction with publication reservations. A failed prepare prevents
        the local commit. The post-commit write can fail after the database has
        committed; this raises to the caller but cannot roll back that commit.
        An absent confirmation remains ambiguous and must block automatic replay.
        """
        if not connection.in_atomic_block:
            raise RuntimeError("restriction preparation requires a transaction")
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(%s, %s)", [1196773963, 1])
            cursor.execute("select nextval('recovery_journal_order_seq')")
            row = cursor.fetchone()
            assert row is not None
            order = int(row[0])
        record = RecoveryRecord(
            operation_id=uuid4(),
            kind="restriction",
            stage="prepared",
            order=order,
            testimony_id=target.testimony_id,
            revision_id=target.revision_id,
            scope=target.scope,
            request_id=target.request_id,
            edition_ids=target.edition_ids,
            account_id=target.account_id,
        )
        append_record(
            self.client,
            self.bucket,
            self.recipient,
            record,
            datetime.now(UTC),
            self.authentication_key,
        )

        def confirm() -> None:
            append_record(
                self.client,
                self.bucket,
                self.recipient,
                replace(record, stage="committed"),
                datetime.now(UTC),
                self.authentication_key,
            )

        transaction.on_commit(confirm)

    def prepare_hide(self, testimony_id: int, baseline_revision_id: int) -> None:
        """Prepare a hide for the exact baseline, without copying its payload."""
        self.prepare(
            RestrictionTarget(testimony_id, baseline_revision_id, None, "testimony")
        )
