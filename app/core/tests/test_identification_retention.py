from datetime import UTC, datetime, timedelta
from io import StringIO
from unittest.mock import patch

import psycopg
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from psycopg.conninfo import make_conninfo

from core.identification_retention import (
    expire_identification_records,
    restricted_connection,
)
from core.models import IdentificationRecord

pytestmark = pytest.mark.django_db(transaction=True)


def test_retention_uses_each_event_anniversary_in_utc() -> None:
    now = datetime(2025, 2, 28, 12, 0, tzinfo=UTC)
    IdentificationRecord.objects.create(
        kind="create",
        email="old@example.com",
        at=datetime(2024, 2, 29, 12, 0, tzinfo=UTC),
    )
    IdentificationRecord.objects.create(
        kind="edit",
        email="new@example.com",
        at=datetime(2024, 2, 29, 12, 0, 1, tzinfo=UTC),
    )
    IdentificationRecord.objects.create(
        kind="account",
        email="old-account@example.com",
        account_created_at=datetime(2019, 1, 1, tzinfo=UTC),
        at=datetime(2020, 2, 29, 12, 0, tzinfo=UTC),
    )
    IdentificationRecord.objects.create(
        kind="account",
        email="new-account@example.com",
        account_created_at=datetime(2019, 1, 1, tzinfo=UTC),
        at=datetime(2020, 2, 29, 12, 0, 1, tzinfo=UTC),
    )
    with psycopg.connect(**connection.get_connection_params()) as conn:
        result = expire_identification_records(conn, now)
    assert (result.account_records, result.content_records) == (1, 1)
    assert set(IdentificationRecord.objects.values_list("email", flat=True)) == {
        "new@example.com",
        "new-account@example.com",
    }


def test_naive_cutoff_does_not_delete_anything() -> None:
    now = datetime.now(UTC)
    IdentificationRecord.objects.create(
        kind="delete", email="old@example.com", at=now - timedelta(days=800)
    )
    with psycopg.connect(**connection.get_connection_params()) as conn:
        with pytest.raises(ValueError, match="timezone-aware"):
            expire_identification_records(conn, now.replace(tzinfo=None))
    assert IdentificationRecord.objects.count() == 1


def test_restricted_connection_refuses_writer_or_other_database() -> None:
    params = connection.get_connection_params()
    writer_url = make_conninfo(
        host=str(params["host"]),
        port=str(params["port"]),
        dbname=str(params["dbname"]),
        user=str(params["user"]),
        password="test",
    )
    with pytest.raises(ValueError, match="must differ"):
        restricted_connection(writer_url)
    other_url = make_conninfo(
        host=str(params["host"]),
        port=str(params["port"]),
        dbname="other",
        user="restricted",
        password="test",
    )
    with pytest.raises(ValueError, match="must match"):
        restricted_connection(other_url)


def test_management_command_requires_explicit_credentials() -> None:
    with (
        patch.dict("os.environ", {}, clear=True),
        pytest.raises(CommandError, match="GUESTBOOK_IDENTIFICATION_DATABASE_URL"),
    ):
        call_command("expire_identification", stdout=StringIO())
