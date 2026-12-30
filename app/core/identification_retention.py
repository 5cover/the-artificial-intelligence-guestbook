"""Expiry of identification evidence using a separately authorized connection."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import psycopg
from django.conf import settings
from django.utils import timezone
from psycopg.conninfo import conninfo_to_dict


@dataclass(frozen=True)
class IdentificationExpiry:
    account_records: int
    content_records: int


def restricted_connection(database_url: str) -> psycopg.Connection[Any]:
    """Require explicit non-writer credentials for the configured operational DB.

    This checks credential separation, not the database grants or provider
    configuration. The dedicated role needs DELETE plus SELECT on kind and at;
    it must not be a member of the ordinary writer or public-read roles.
    """
    try:
        params = conninfo_to_dict(database_url)
    except psycopg.ProgrammingError as exc:
        raise ValueError("invalid restricted database configuration") from exc
    required = {"host", "port", "dbname", "user", "password"}
    if not all(params.get(name) for name in required):
        raise ValueError("restricted database credentials and endpoint are required")
    default = settings.DATABASES["default"]
    reader = settings.DATABASES.get("public", {})
    if params["user"] in {default.get("USER"), reader.get("USER")}:
        raise ValueError("restricted database user must differ from public users")
    if (params["host"], params["port"], params["dbname"]) != (
        default["HOST"],
        str(default["PORT"] or "5432"),
        default["NAME"],
    ):
        raise ValueError(
            "restricted database endpoint must match the operational database"
        )
    return psycopg.connect(database_url)


def expire_identification_records(
    conn: psycopg.Connection[Any], now: datetime
) -> IdentificationExpiry:
    """Delete only evidence whose statutory retention clock has run to its end.

    `at` is the account closure instant for account rows and the operation instant
    for create/edit/delete rows. PostgreSQL calendar intervals, evaluated in UTC,
    give each row its own one- or five-year anniversary. Both deletions commit or
    roll back together; no email or individual record is returned or logged.
    Authorization and credential isolation belong to the caller and DB grants.
    """
    if timezone.is_naive(now):
        raise ValueError("a timezone-aware instant is required")
    with conn.transaction():
        with conn.cursor() as cursor:
            cursor.execute("set local time zone 'utc'")
            cursor.execute(
                "delete from core_identificationrecord where kind = 'account' and at + interval '5 years' <= %s",
                [now],
            )
            accounts = cursor.rowcount
            cursor.execute(
                "delete from core_identificationrecord where kind in ('create', 'edit', 'delete') and at + interval '1 year' <= %s",
                [now],
            )
            content = cursor.rowcount
    return IdentificationExpiry(accounts, content)
