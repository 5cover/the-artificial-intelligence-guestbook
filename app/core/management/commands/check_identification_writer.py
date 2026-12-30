"""Check that the ordinary application role can append but not read evidence."""

from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = "Verify the ordinary role's identification-store privileges."

    def handle(self, *args: Any, **options: Any) -> None:
        with connection.cursor() as cursor:
            cursor.execute(
                "select current_user, "
                "has_table_privilege('core_identificationrecord', 'insert'), "
                "has_table_privilege('core_identificationrecord', 'select,update,delete,truncate,references,trigger'), "
                "has_any_column_privilege('core_identificationrecord', 'select,update,references'), "
                "has_sequence_privilege(pg_get_serial_sequence('core_identificationrecord', 'id'), 'usage')"
            )
            row = cursor.fetchone()
        assert row is not None
        role, insert, table_access, column_access, sequence_usage = row
        if not insert or not sequence_usage or table_access or column_access:
            raise CommandError(
                "Application role must append identification evidence without read or modification access."
            )
        self.stdout.write(
            f"Application role {role} has the expected identification privileges."
        )
