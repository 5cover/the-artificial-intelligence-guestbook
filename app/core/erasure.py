"""Lifecycle-owned mutation for a published testimony withdrawal."""

from datetime import datetime

from core.models import ConsentRecord, ParentalRequest, Revision, Testimony


def erase_published_payload(testimony: Testimony, now: datetime) -> None:
    """Reduce a locked testimony to a tombstone in the caller's transaction."""
    testimony.state = "withdrawn"
    testimony.account = None
    testimony.archived_revision = None
    testimony.contributor_hiding = None
    testimony.licence = None
    testimony.received_at = None
    testimony.published_at = None
    testimony.withdrawn_at = now
    testimony.save(
        update_fields=[
            "state",
            "account",
            "archived_revision",
            "contributor_hiding",
            "licence",
            "received_at",
            "published_at",
            "withdrawn_at",
        ]
    )
    ParentalRequest.objects.filter(revision__testimony=testimony).delete()
    ConsentRecord.objects.filter(testimony=testimony).update(
        revision=None,
        declared_age_band=None,
        consent_locale=None,
        parent_withdrawal_token_hash=None,
    )
    Revision.objects.filter(testimony=testimony).delete()
