"""Check the public database role's effective privileges before deployment."""

from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections

PUBLIC_VIEWS = {
    "archive_public_testimony",
    "archive_public_timeline",
    "archive_public_withdrawn",
    "archive_public_withdrawal_editions",
}


class Command(BaseCommand):
    help = "Verify the configured public database role cannot read private relations."

    def handle(self, *args: Any, **options: Any) -> None:
        alias = settings.PUBLIC_READ_DATABASE
        if alias == "default":
            raise CommandError("Public reader is not a separate database connection.")
        with connections[alias].cursor() as cursor:
            cursor.execute(
                "select current_user, rolsuper, rolcreaterole, rolcreatedb, rolbypassrls "
                "from pg_roles where rolname = current_user"
            )
            role, superuser, create_role, create_db, bypass_rls = cursor.fetchone()
            if superuser or create_role or create_db or bypass_rls:
                raise CommandError("Public reader has administrative role privileges.")
            cursor.execute(
                "select c.relname, c.relkind, "
                "has_table_privilege(c.oid, 'select'), "
                "has_any_column_privilege(c.oid, 'select'), "
                "has_table_privilege(c.oid, 'insert,update,delete,truncate,references,trigger'), "
                "has_any_column_privilege(c.oid, 'insert,update,references') "
                "from pg_class c join pg_namespace n on n.oid = c.relnamespace "
                "where n.nspname = current_schema() and c.relkind in ('r', 'p', 'v', 'm', 'f')"
            )
            relations = cursor.fetchall()
        found = set()
        for (
            name,
            kind,
            select_table,
            select_column,
            write_table,
            write_column,
        ) in relations:
            if name in PUBLIC_VIEWS:
                if kind != "v" or not select_table or write_table or write_column:
                    raise CommandError(f"Public view {name} has incorrect privileges.")
                found.add(name)
            elif select_table or select_column or write_table or write_column:
                raise CommandError(
                    f"Public reader can access non-public relation {name}."
                )
        if found != PUBLIC_VIEWS:
            raise CommandError("One or more public views are missing.")
        self.stdout.write(f"Public reader {role} has the expected relation privileges.")
