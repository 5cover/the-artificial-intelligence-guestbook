"""Publication reservations backed by PostgreSQL and the recovery journal."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

import psycopg
from django.db import connection

from recovery_service.journal import ObjectWriter, RecoveryRecord, append_record


@dataclass(frozen=True)
class PublicationReservations:
    """Reserve public IDs before publication with independently stored evidence.

    Call only inside the same transaction that will publish the candidate, after
    acquiring the testimony lock. All journal writers must use the same advisory
    lock before allocating journal order. Sequence values are not rolled back.
    A provider error leaves publication uncommitted; if its write reached storage,
    the resulting reservation remains a gap and must be applied on restore.

    The deployment must first configure independent, lock-enabled object storage,
    stable encryption and authentication keys and a verified current inventory.
    This class does not establish those prerequisites or configure credentials.
    """

    client: ObjectWriter
    bucket: str
    recipient: str
    authentication_key: bytes = field(repr=False)

    def reserve_public_id(self, testimony_id: int, revision_id: int) -> str:
        if not connection.in_atomic_block:
            raise RuntimeError("publication reservation requires a transaction")
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(%s, %s)", [1196773963, 1])
            cursor.execute("select nextval('recovery_journal_order_seq')")
            row = cursor.fetchone()
            assert row is not None
            order = int(row[0])
            cursor.execute("select nextval('recovery_public_id_seq')")
            row = cursor.fetchone()
            assert row is not None
            public_id = int(row[0])
        append_record(
            self.client,
            self.bucket,
            self.recipient,
            RecoveryRecord(
                operation_id=uuid4(),
                kind="reservation",
                stage="prepared",
                order=order,
                testimony_id=testimony_id,
                revision_id=revision_id,
                public_id=public_id,
            ),
            datetime.now(UTC),
            self.authentication_key,
        )
        return str(public_id)

    def reserve_revision(
        self, testimony_id: int, revision_id: int, latest_db_revision: int
    ) -> int:
        """Reserve a revision number without rolling back its allocation.

        The testimony must already exist and the caller must hold its row lock
        in the current transaction. The journal advisory lock precedes a short,
        separate autocommit connection that touches only the scalar floor table;
        that table has no foreign key and never waits on the testimony row.
        An allocation or journal failure can leave a gap, never a reusable number.
        After restoring a backup, rebuild floors from independently verified
        journal evidence before letting any publication transaction start.
        """
        if not connection.in_atomic_block:
            raise RuntimeError("revision reservation requires a transaction")
        if testimony_id < 1 or revision_id < 1 or latest_db_revision < 0:
            raise ValueError("invalid revision reservation target")
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(%s, %s)", [1196773963, 1])
            cursor.execute("select nextval('recovery_journal_order_seq')")
            row = cursor.fetchone()
            assert row is not None
            order = int(row[0])
        params = connection.get_connection_params()
        with psycopg.connect(autocommit=True, **params) as allocator:
            with allocator.cursor() as cursor:
                cursor.execute(
                    "insert into recovery_revision_floor (testimony_id, revision_floor) "
                    "values (%s, %s + 1) "
                    "on conflict (testimony_id) do update set revision_floor = "
                    "greatest(recovery_revision_floor.revision_floor + 1, excluded.revision_floor) "
                    "returning revision_floor",
                    [testimony_id, latest_db_revision],
                )
                row = cursor.fetchone()
                assert row is not None
                revision_number = int(row[0])
        append_record(
            self.client,
            self.bucket,
            self.recipient,
            RecoveryRecord(
                operation_id=uuid4(),
                kind="reservation",
                stage="prepared",
                order=order,
                testimony_id=testimony_id,
                revision_id=revision_id,
                revision_number=revision_number,
            ),
            datetime.now(UTC),
            self.authentication_key,
        )
        return revision_number
