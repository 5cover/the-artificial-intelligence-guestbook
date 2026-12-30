"""Check effective role privileges on moderator credentials and sessions."""

import os

from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = "Verify the private moderator tables are inaccessible to public roles."

    def handle(self, *args: object, **options: object) -> None:
        public_roles = {
            name
            for name in (
                os.environ.get("GUESTBOOK_DB_USER", ""),
                os.environ.get("GUESTBOOK_PUBLIC_DB_USER", ""),
            )
            if name
        }
        if not public_roles:
            raise CommandError("Public database role names must be configured.")
        tables = (
            "backoffice_moderatorcredential",
            "backoffice_recoverycode",
            "backoffice_moderatorsession",
        )
        permissions = (
            "select",
            "insert",
            "update",
            "delete",
            "truncate",
            "references",
            "trigger",
        )
        with connection.cursor() as cursor:
            cursor.execute("select current_user")
            row = cursor.fetchone()
            assert row is not None
            private_role = row[0]
            if private_role in public_roles:
                raise CommandError("Private and public database roles must differ.")
            for table in tables:
                for privilege in permissions:
                    cursor.execute(
                        "select has_table_privilege(%s, %s, %s)",
                        [private_role, table, privilege],
                    )
                    result = cursor.fetchone()
                    assert result is not None
                    if (
                        privilege in {"select", "insert", "update", "delete"}
                        and not result[0]
                    ):
                        raise CommandError(
                            f"Private role lacks {privilege} on {table}."
                        )
                    for role in public_roles:
                        cursor.execute(
                            "select has_table_privilege(%s, %s, %s)",
                            [role, table, privilege],
                        )
                        result = cursor.fetchone()
                        assert result is not None
                        if result[0]:
                            raise CommandError(
                                f"Public role {role} has {privilege} on {table}."
                            )
                for role in public_roles:
                    for privilege in ("select", "insert", "update", "references"):
                        cursor.execute(
                            "select has_any_column_privilege(%s, %s, %s)",
                            [role, table, privilege],
                        )
                        result = cursor.fetchone()
                        assert result is not None
                        if result[0]:
                            raise CommandError(
                                f"Public role {role} has column {privilege} on {table}."
                            )
            for table in tables[:2]:
                cursor.execute("select pg_get_serial_sequence(%s, 'id')", [table])
                result = cursor.fetchone()
                assert result is not None
                sequence = result[0]
                cursor.execute(
                    "select has_sequence_privilege(%s, %s, 'usage')",
                    [private_role, sequence],
                )
                result = cursor.fetchone()
                assert result is not None
                if not result[0]:
                    raise CommandError(
                        f"Private role lacks sequence usage for {table}."
                    )
        self.stdout.write(
            "Moderator credential and session privileges match the required boundary."
        )
