"""Explicit configuration for an independently hosted journal writer."""

from dataclasses import dataclass, field
from typing import cast
from urllib.parse import urlsplit

import boto3  # type: ignore[import-untyped]
import pyrage  # type: ignore[import-untyped]
from botocore.config import Config  # type: ignore[import-untyped]

from recovery_service.journal import ObjectWriter
from recovery_service.reservations import PublicationReservations
from recovery_service.restrictions import RecoveryRestrictions


@dataclass(frozen=True)
class JournalConfiguration:
    """Values provisioned outside application code; secrets must not be logged."""

    endpoint_url: str
    region: str
    bucket: str
    recipient: str
    identity: str = field(repr=False)
    access_key: str = field(repr=False)
    secret_key: str = field(repr=False)
    authentication_key: bytes = field(repr=False)

    def publication_reservations(self) -> PublicationReservations:
        """Create bounded S3 callbacks; this does not verify launch prerequisites."""
        parsed = urlsplit(self.endpoint_url)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or not self.region
            or not self.bucket
            or not self.recipient
            or not self.access_key
            or not self.secret_key
            or len(self.authentication_key) < 32
        ):
            raise ValueError("invalid journal configuration")
        try:
            recipient = pyrage.x25519.Recipient.from_str(self.recipient)
        except (ValueError, TypeError, pyrage.RecipientError):
            raise ValueError(
                "invalid required setting: RECOVERY_JOURNAL_AGE_RECIPIENT"
            ) from None
        try:
            identity = pyrage.x25519.Identity.from_str(self.identity)
        except (ValueError, TypeError, pyrage.IdentityError):
            raise ValueError(
                "invalid required setting: RECOVERY_JOURNAL_AGE_IDENTITY"
            ) from None
        if str(identity.to_public()) != str(recipient):
            raise ValueError("RECOVERY_JOURNAL_AGE_IDENTITY does not match recipient")
        client = cast(
            ObjectWriter,
            boto3.client(
                "s3",
                endpoint_url=self.endpoint_url,
                region_name=self.region,
                aws_access_key_id=self.access_key,
                aws_secret_access_key=self.secret_key,
                config=Config(
                    connect_timeout=3,
                    read_timeout=5,
                    retries={"total_max_attempts": 1},
                ),
            ),
        )
        return PublicationReservations(
            client, self.bucket, self.recipient, self.authentication_key
        )

    def restrictions(self) -> RecoveryRestrictions:
        """Use the same explicit provider configuration for restrictions."""
        reservations = self.publication_reservations()
        return RecoveryRestrictions(
            reservations.client, self.bucket, self.recipient, self.authentication_key
        )


def journal_configuration_from_settings() -> JournalConfiguration:
    """Load mandatory settings, rejecting incomplete or invalid configuration.

    This is only configuration validation. It does not verify provider
    retention, independent recovery access, the current inventory, or replay.
    No caller should treat it as permission to enable public operations.
    """
    import re

    from django.conf import settings

    names = (
        "RECOVERY_JOURNAL_ENDPOINT",
        "RECOVERY_JOURNAL_REGION",
        "RECOVERY_JOURNAL_BUCKET",
        "RECOVERY_JOURNAL_AGE_RECIPIENT",
        "RECOVERY_JOURNAL_AGE_IDENTITY",
        "RECOVERY_JOURNAL_ACCESS_KEY",
        "RECOVERY_JOURNAL_SECRET_KEY",
        "RECOVERY_JOURNAL_AUTHENTICATION_KEY_HEX",
    )
    values: list[str] = []
    for name in names:
        value: object = getattr(settings, name, None)
        if not isinstance(value, str) or not value:
            raise ValueError(f"missing or invalid required setting: {name}")
        values.append(value)
    endpoint, region, bucket, recipient, identity, access_key, secret_key, key_hex = (
        values
    )
    if re.fullmatch(r"(?:[0-9a-fA-F]{2}){32,}", key_hex) is None:
        raise ValueError(
            "invalid required setting: RECOVERY_JOURNAL_AUTHENTICATION_KEY_HEX"
        )
    configuration = JournalConfiguration(
        endpoint_url=endpoint,
        region=region,
        bucket=bucket,
        recipient=recipient,
        identity=identity,
        access_key=access_key,
        secret_key=secret_key,
        authentication_key=bytes.fromhex(key_hex),
    )
    configuration.publication_reservations()
    return configuration
