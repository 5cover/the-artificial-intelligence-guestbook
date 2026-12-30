import secrets
from argparse import ArgumentParser

import pyotp
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from backoffice.authentication import _digest
from backoffice.models import ModeratorCredential, RecoveryCode


class Command(BaseCommand):
    help = "Create a private moderator credential and print its one-time enrolment material."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("name")

    def handle(self, *args: object, **options: object) -> None:
        name = options["name"]
        if not isinstance(name, str) or not name.strip() or len(name) > 100:
            raise CommandError("Name must contain 1 to 100 characters.")
        secret = pyotp.random_base32()
        codes = [secrets.token_hex(16) for _ in range(10)]
        try:
            with transaction.atomic():
                moderator = ModeratorCredential.objects.create(
                    name=name, totp_secret=secret
                )
                RecoveryCode.objects.bulk_create(
                    [
                        RecoveryCode(moderator=moderator, digest=_digest(code))
                        for code in codes
                    ]
                )
        except IntegrityError as exc:
            raise CommandError("Moderator enrolment could not be stored.") from exc
        uri = pyotp.TOTP(secret).provisioning_uri(
            name=name, issuer_name="The Artificial Intelligence Guestbook"
        )
        self.stdout.write(
            "Save the enrolment URI and recovery codes securely. They will not be shown again."
        )
        self.stdout.write(uri)
        for code in codes:
            self.stdout.write(code)
