"""Deliver pending ordinary outcomes without retrying uncertain handoffs."""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from notifications.service import deliver_one


class Command(BaseCommand):
    help = "Deliver pending outcome messages; stop and alert on uncertain delivery."

    def handle(self, *args: object, **options: object) -> None:
        sent = 0
        while True:
            outcome = deliver_one(timezone.now())
            if outcome == "empty":
                self.stdout.write(f"outcome messages sent: {sent}")
                return
            if outcome != "sent":
                raise CommandError(
                    f"Outcome delivery requires custodian attention: {outcome}"
                )
            sent += 1
