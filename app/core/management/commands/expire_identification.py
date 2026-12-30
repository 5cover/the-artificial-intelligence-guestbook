"""Run statutory evidence expiry with explicit restricted credentials."""

import os

import psycopg
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.identification_retention import (
    expire_identification_records,
    restricted_connection,
)


class Command(BaseCommand):
    help = "Expire identification records using a separate restricted database role."

    def handle(self, *args: object, **options: object) -> None:
        database_url = os.environ.get("GUESTBOOK_IDENTIFICATION_DATABASE_URL", "")
        if not database_url:
            raise CommandError("GUESTBOOK_IDENTIFICATION_DATABASE_URL is required")
        try:
            with restricted_connection(database_url) as conn:
                result = expire_identification_records(conn, timezone.now())
        except (ValueError, psycopg.Error):
            raise CommandError(
                "Identification expiry failed; check restricted database configuration and privileges."
            ) from None
        self.stdout.write(
            f"account identification records deleted: {result.account_records}"
        )
        self.stdout.write(
            f"content operation identification records deleted: {result.content_records}"
        )
