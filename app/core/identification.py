"""Append legally retained identification evidence without reading the store."""

from datetime import datetime
from typing import Literal

from django.db import connection

IdentificationKind = Literal["account", "create", "edit", "delete"]


def record_identification(
    kind: IdentificationKind,
    email: str,
    at: datetime,
    *,
    account_created_at: datetime | None = None,
) -> None:
    """Append evidence in the caller's transaction without returning a row.

    Submission, edit and deletion must commit their evidence and domain change
    together. The ordinary service role needs insert and sequence usage, not
    select or update on the restricted table. Invalid account timestamp presence
    or ordering is rejected by the database constraints. This function does not
    authorize a disclosure or implement the expiry procedure.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("identification evidence requires a transaction")
    with connection.cursor() as cursor:
        cursor.execute(
            "insert into core_identificationrecord (kind, email, account_created_at, at) "
            "values (%s, %s, %s, %s)",
            [kind, email, account_created_at, at],
        )
