"""Exercise the local publication composition with an in-memory object-store double."""

from hashlib import sha256

import pyrage  # type: ignore[import-untyped]
import pytest
from django.test import Client

from core.models import Account, ParentalRequest
from core.operations import (
    Submission,
    approve_candidate,
    confirm_parental_authorization,
    submit_testimony,
)
from guestbook.notification_delivery import dispatch_message
from privacy_service.models import EditionGate
from recovery_service.reservations import PublicationReservations
from recovery_service.tests.test_journal import KEY, Writer

pytestmark = pytest.mark.django_db(transaction=True)


def test_two_authorities_and_independent_reservations_compose(client: Client) -> None:
    EditionGate.objects.get_or_create(pk=1)
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    journal = PublicationReservations(writer, "bucket", str(identity.to_public()), KEY)
    account = Account.objects.create(email="child@example.org")
    testimony = submit_testimony(
        account.pk,
        Submission(
            "A first-person testimony",
            "en",
            "under-16",
            "en",
            parent_email="parent@example.org",
            parent_token_hash=sha256(b"parent-proof").hexdigest(),
        ),
    )
    revision = testimony.revisions.get()
    assert (
        approve_candidate(
            testimony.pk,
            revision.pk,
            "moderator",
            journal.reserve_public_id,
            journal.reserve_revision,
            dispatch=dispatch_message,
        )
        is None
    )
    assert len(writer.calls) == 0
    assert client.get("/data/testimonies/1.json").status_code == 404
    public_id = confirm_parental_authorization(
        testimony.pk,
        revision.pk,
        "parent-proof",
        sha256(b"receipt").hexdigest(),
        journal.reserve_public_id,
        journal.reserve_revision,
    )
    assert public_id is not None
    assert len(writer.calls) == 2
    assert not ParentalRequest.objects.filter(revision=revision).exists()
    response = client.get(f"/data/testimonies/{public_id}.json")
    assert response.status_code == 200
    assert response.json()["body"] == "A first-person testimony"
    assert b"child@example.org" not in response.content
    assert b"parent@example.org" not in response.content
