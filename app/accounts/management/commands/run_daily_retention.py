"""Run the implemented daily cleanup and alert while the schedule is incomplete."""

from functools import partial

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.retention import expire_due_parental_requests, expire_ephemeral_data
from guestbook.notification_delivery import dispatch_message
from guestbook.parental_expiry import expire_and_notify


class Command(BaseCommand):
    help = "Run safe ephemeral retention; fail until the remaining schedule is implemented."

    def handle(self, *args: object, **options: object) -> None:
        now = timezone.now()
        result = expire_ephemeral_data(now)
        parental = expire_due_parental_requests(
            now, expire=partial(expire_and_notify, dispatch=dispatch_message)
        )
        self.stdout.write(f"sign-in tokens deleted: {result.sign_in_tokens}")
        self.stdout.write(f"rate-limit events deleted: {result.rate_limit_events}")
        self.stdout.write(f"expired sessions deleted: {result.sessions}")
        self.stdout.write(f"parental requests expired: {parental.expired}")
        self.stdout.write(f"parental requests deferred: {parental.deferred}")
        raise CommandError(
            "Daily retention remains incomplete: parental, moderation, identification, account and other scheduled policies require implementation and operational recovery prerequisites."
        )
