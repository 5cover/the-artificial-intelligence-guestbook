import json
from typing import cast

import pyrage  # type: ignore[import-untyped]
import pytest
from django.utils import timezone

from archive_service.tests.test_capture import published
from privacy_service.models import (
    EditionMembership,
    EditionRelease,
    WithdrawalConfirmation,
    WithdrawalRequest,
)
from privacy_service.operations import request_withdrawal
from recovery_service.privacy import verify_withdrawal_with_journal
from recovery_service.restrictions import RecoveryRestrictions
from recovery_service.tests.test_journal import KEY, Writer

pytestmark = pytest.mark.django_db(transaction=True)


def test_verification_journals_exact_baseline_and_editions() -> None:
    testimony = published()
    release = EditionRelease.objects.create(edition_id="2026.0", state="published")
    EditionMembership.objects.create(
        release=release,
        testimony=testimony,
        revision=testimony.archived_revision,
        consent_path="self",
    )
    assert testimony.account_id is not None
    now = timezone.now()
    target, token = request_withdrawal(
        testimony.account_id, testimony.pk, "testimony", now
    )
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    journal = RecoveryRestrictions(writer, "bucket", str(identity.to_public()), KEY)

    verify_withdrawal_with_journal(target, token, now, journal)

    records = [
        json.loads(pyrage.decrypt(cast(bytes, call["Body"]), [identity]))["record"]
        for call in writer.calls
    ]
    assert [record["stage"] for record in records] == ["prepared", "committed"]
    assert records[0]["testimony_id"] == testimony.pk
    assert records[0]["revision_id"] == testimony.archived_revision_id
    assert records[0]["edition_ids"] == ["2026.0"]
    release.refresh_from_db()
    assert release.state == "blocked"
    assert WithdrawalRequest.objects.get(pk=target.request_id).blocked


def test_journal_prepare_failure_does_not_consume_proof() -> None:
    class FailingWriter(Writer):
        def put_object(self, **kwargs: object) -> dict[str, object]:
            raise OSError("journal unavailable")

    testimony = published()
    assert testimony.account_id is not None
    now = timezone.now()
    target, token = request_withdrawal(
        testimony.account_id, testimony.pk, "testimony", now
    )
    identity = pyrage.x25519.Identity.generate()
    journal = RecoveryRestrictions(
        FailingWriter(), "bucket", str(identity.to_public()), KEY
    )
    with pytest.raises(OSError, match="journal unavailable"):
        verify_withdrawal_with_journal(target, token, now, journal)
    assert not WithdrawalRequest.objects.get(pk=target.request_id).blocked
    assert (
        WithdrawalConfirmation.objects.get(request_id=target.request_id).consumed_at
        is None
    )


def test_failed_journal_confirmation_keeps_verified_request_blocked() -> None:
    class ConfirmationFailure(Writer):
        def put_object(self, **kwargs: object) -> dict[str, object]:
            if self.calls:
                raise OSError("confirmation unavailable")
            return super().put_object(**kwargs)

    testimony = published()
    assert testimony.account_id is not None
    now = timezone.now()
    target, token = request_withdrawal(
        testimony.account_id, testimony.pk, "testimony", now
    )
    identity = pyrage.x25519.Identity.generate()
    journal = RecoveryRestrictions(
        ConfirmationFailure(), "bucket", str(identity.to_public()), KEY
    )
    with pytest.raises(OSError, match="confirmation unavailable"):
        verify_withdrawal_with_journal(target, token, now, journal)
    request = WithdrawalRequest.objects.get(pk=target.request_id)
    assert request.blocked and request.verified_at == now
    assert WithdrawalConfirmation.objects.get(request=request).consumed_at == now
