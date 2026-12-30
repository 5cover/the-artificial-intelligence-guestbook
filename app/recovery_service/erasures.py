"""Durable journal preparation and confirmation for withdrawal and closure."""

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from django.db import connection

from core.models import Account, Testimony
from privacy_service.models import WithdrawalRequest
from privacy_service.operations import (
    RequestTarget,
    close_account,
    erase_published_testimony,
)
from recovery_service.journal import ObjectWriter, RecoveryRecord, append_record
from recovery_service.models import ErasureInstruction


@dataclass(frozen=True)
class ErasureJournal:
    """Record exact erasure evidence while retaining no testimony payload.

    Use through `erase_published_with_journal`, which supplies one operation
    timestamp to both the domain and journal. Preparation runs under the domain's
    testimony and edition locks and stores retry metadata in the same DB
    transaction as erasure. Confirmation runs only after that transaction commits.
    Narrow corrections and other erasure scopes are not authorized by this adapter.
    """

    client: ObjectWriter
    bucket: str
    recipient: str
    authentication_key: bytes = field(repr=False)
    effective_at: datetime

    def prepare(self, target: RequestTarget) -> None:
        if not connection.in_atomic_block:
            raise RuntimeError("erasure preparation requires a transaction")
        if target.scope not in {"testimony", "account"}:
            raise ValueError("unsupported erasure scope")
        testimony = (
            Testimony.objects.select_for_update().get(pk=target.testimony_id)
            if target.testimony_id is not None
            else None
        )
        account_id = target.account_id
        if target.scope == "testimony":
            if (
                testimony is None
                or testimony.account_id is None
                or testimony.archived_revision_id is None
            ):
                raise ValueError("erasure target lacks exact publication identity")
            account_id = testimony.account_id
        elif account_id is None or not Account.objects.filter(pk=account_id).exists():
            raise ValueError("account erasure target does not exist")
        if testimony is not None and testimony.account_id != account_id:
            raise ValueError("erasure account and testimony differ")
        if (
            testimony is None
            and target.scope == "account"
            and Testimony.objects.filter(account_id=account_id).exists()
        ):
            raise ValueError("account erasure omits a linked testimony")
        public_id = testimony.public_id if testimony is not None else None
        if public_id is not None and re.fullmatch(r"[1-9][0-9]*", public_id) is None:
            raise ValueError("invalid public identifier")
        if target.scope == "testimony" and public_id is None:
            raise ValueError("published erasure requires a public identifier")
        revision_id = testimony.archived_revision_id if testimony is not None else None
        if testimony is not None and revision_id is None:
            revision_id = (
                testimony.revisions.order_by("-sequence")
                .values_list("id", flat=True)
                .first()
            )
            if revision_id is None:
                raise ValueError("erasure testimony lacks a revision")
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(%s, %s)", [1196773963, 1])
            cursor.execute("select nextval('recovery_journal_order_seq')")
            row = cursor.fetchone()
            assert row is not None
            order = int(row[0])
        instruction = ErasureInstruction(
            operation_id=uuid4(),
            request_id=target.request_id,
            scope=target.scope,
            testimony_id=testimony.pk if testimony is not None else None,
            revision_id=revision_id,
            account_id=account_id,
            public_id=int(public_id) if public_id is not None else None,
            order=order,
            effective_at=self.effective_at,
        )
        append_record(
            self.client,
            self.bucket,
            self.recipient,
            _record(instruction, "prepared"),
            datetime.now(UTC),
            self.authentication_key,
        )
        instruction.save(force_insert=True)

    def confirm(self, target: RequestTarget) -> None:
        """Confirm a locally committed exact instruction, safely retrying failures.

        Each attempt is a new encrypted object with the same operation identity.
        An S3 timeout may mean the object exists; retries append another copy,
        and restore deduplicates matching evidence. Never call from an open DB
        transaction: exiting a nested atomic block is not proof of commit.
        """
        if connection.in_atomic_block:
            raise RuntimeError("erasure confirmation requires a committed transaction")
        instruction = ErasureInstruction.objects.filter(
            request_id=target.request_id
        ).first()
        if instruction is None:
            if WithdrawalRequest.objects.filter(
                pk=target.request_id, journal_confirmed_at__isnull=False
            ).exists():
                return
            raise ValueError("committed erasure instruction is missing")
        if (
            target.scope != instruction.scope
            or target.testimony_id != instruction.testimony_id
            or (
                target.scope == "account"
                and target.account_id != instruction.account_id
            )
        ):
            raise ValueError("confirmation target differs from prepared erasure")
        append_record(
            self.client,
            self.bucket,
            self.recipient,
            _record(instruction, "committed"),
            datetime.now(UTC),
            self.authentication_key,
        )


def _record(instruction: ErasureInstruction, stage: str) -> RecoveryRecord:
    from typing import Literal, cast

    if stage not in {"prepared", "committed"}:
        raise ValueError("invalid erasure journal stage")
    return RecoveryRecord(
        operation_id=instruction.operation_id,
        kind="erasure",
        stage=cast(Literal["prepared", "committed"], stage),
        order=instruction.order,
        testimony_id=instruction.testimony_id,
        revision_id=instruction.revision_id,
        account_id=instruction.account_id,
        public_id=instruction.public_id,
        request_id=instruction.request_id,
        scope=cast(Literal["testimony", "account"], instruction.scope),
        effective_at=instruction.effective_at.astimezone(UTC).isoformat(),
    )


def erase_published_with_journal(
    request_id: int,
    now: datetime,
    client: ObjectWriter,
    bucket: str,
    recipient: str,
    authentication_key: bytes,
) -> None:
    """Compose withdrawal and journal with one timestamp and no outer transaction."""
    if connection.in_atomic_block:
        raise RuntimeError("withdrawal orchestration must own its commit boundary")
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("withdrawal time must include a timezone")
    journal = ErasureJournal(client, bucket, recipient, authentication_key, now)
    erase_published_testimony(request_id, now, journal.prepare, journal.confirm)
    ErasureInstruction.objects.filter(request_id=request_id).delete()


def close_account_with_journal(
    request_id: int,
    now: datetime,
    client: ObjectWriter,
    bucket: str,
    recipient: str,
    authentication_key: bytes,
) -> None:
    """Compose account closure and journal with one timestamp and commit boundary."""
    if connection.in_atomic_block:
        raise RuntimeError("account closure orchestration must own its commit boundary")
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("account closure time must include a timezone")
    journal = ErasureJournal(client, bucket, recipient, authentication_key, now)
    close_account(request_id, now, journal.prepare, journal.confirm)
    ErasureInstruction.objects.filter(request_id=request_id).delete()
