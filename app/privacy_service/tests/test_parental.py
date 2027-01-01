from hashlib import sha256

import pytest
from django.utils import timezone

from core.models import Account, ConsentRecord, Revision, Testimony
from privacy_service.models import (
    EditionGate,
    EditionMembership,
    EditionRelease,
    WithdrawalRequest,
)
from privacy_service.operations import InvalidConfirmation
from privacy_service.parental import (
    ParentalRestriction,
    withdraw_parental_authorization,
)

pytestmark = pytest.mark.django_db


def make_case(
    self_baseline: bool,
) -> tuple[Testimony, ConsentRecord, EditionRelease, EditionRelease]:
    now = timezone.now()
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="child@example.com")
    testimony = Testimony.objects.create(
        account=account,
        state="published",
        public_id="1",
        received_at=now,
        published_at=now,
    )
    parental_revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="Earlier",
        language="en",
        submitted_at=now,
    )
    consent = ConsentRecord.objects.create(
        testimony=testimony,
        revision=parental_revision,
        declared_age_band="under-16",
        publication_consent_at=now,
        parental_consent_at=now,
        parental_method="email-link",
        parent_withdrawal_token_hash=sha256(b"receipt").hexdigest(),
        consent_locale="en",
    )
    baseline = parental_revision
    if self_baseline:
        baseline = Revision.objects.create(
            testimony=testimony,
            sequence=2,
            state="approved",
            body="Now",
            language="en",
            submitted_at=now,
        )
        ConsentRecord.objects.create(
            testimony=testimony,
            revision=baseline,
            declared_age_band="16-or-over",
            publication_consent_at=now,
            consent_locale="en",
        )
    testimony.archived_revision = baseline
    testimony.save(update_fields=["archived_revision"])
    parent_release = EditionRelease.objects.create(
        edition_id="2026.0", state="published"
    )
    self_release = EditionRelease.objects.create(edition_id="2027.0", state="published")
    EditionMembership.objects.create(
        release=parent_release,
        testimony=testimony,
        revision=parental_revision,
        consent_path="parental",
    )
    EditionMembership.objects.create(
        release=self_release,
        testimony=testimony,
        revision=baseline,
        consent_path="self",
    )
    return testimony, consent, parent_release, self_release


def test_self_consented_baseline_stays_public_but_parental_editions_are_blocked() -> (
    None
):
    testimony, consent, parent_release, self_release = make_case(True)
    baseline_id = testimony.archived_revision_id
    assert baseline_id is not None
    calls: list[ParentalRestriction] = []
    result = withdraw_parental_authorization(
        "receipt", baseline_id, timezone.now(), calls.append
    )
    assert result.scope == "parental-editions-only"
    assert result.testimony_id == testimony.pk
    assert result.edition_ids == ("2026.0",)
    assert calls == [result]
    parent_release.refresh_from_db()
    self_release.refresh_from_db()
    consent.refresh_from_db()
    request = WithdrawalRequest.objects.get(pk=result.request_id)
    assert parent_release.state == "blocked"
    assert self_release.state == "published"
    assert request.verified_at is not None and not request.blocked
    from core.protection import is_protected

    assert request.testimony_id is not None
    assert not is_protected(request.testimony_id)
    assert consent.parent_withdrawal_token_hash is None
    with pytest.raises(InvalidConfirmation):
        withdraw_parental_authorization(
            "receipt", baseline_id, timezone.now(), calls.append
        )


def test_parental_baseline_blocks_testimony_and_all_hosted_editions() -> None:
    testimony, _, parent_release, self_release = make_case(False)
    baseline_id = testimony.archived_revision_id
    assert baseline_id is not None
    result = withdraw_parental_authorization(
        "receipt", baseline_id, timezone.now(), lambda _: None
    )
    assert result.scope == "testimony"
    assert result.edition_ids == ("2026.0", "2027.0")
    assert WithdrawalRequest.objects.get(pk=result.request_id).blocked
    from core.protection import is_protected

    assert is_protected(result.testimony_id)
    assert (
        EditionRelease.objects.filter(
            pk__in=[parent_release.pk, self_release.pk], state="blocked"
        ).count()
        == 2
    )
    assert result.testimony_id == testimony.pk


def test_failed_durable_restriction_rolls_back_receipt_request_and_editions() -> None:
    testimony, consent, parent_release, _ = make_case(False)
    baseline_id = testimony.archived_revision_id
    assert baseline_id is not None

    def fail(_: ParentalRestriction) -> None:
        raise OSError("journal unavailable")

    with pytest.raises(OSError):
        withdraw_parental_authorization("receipt", baseline_id, timezone.now(), fail)
    consent.refresh_from_db()
    parent_release.refresh_from_db()
    assert consent.parent_withdrawal_token_hash == sha256(b"receipt").hexdigest()
    assert parent_release.state == "published"
    assert not WithdrawalRequest.objects.exists()


def test_unpublished_withdrawal_fails_closed_without_recovery_contract() -> None:
    from privacy_service.operations import ErasureUnavailable

    testimony, consent, _, _ = make_case(False)
    baseline_id = testimony.archived_revision_id
    assert baseline_id is not None
    testimony.archived_revision = None
    testimony.state = "submitted"
    testimony.public_id = None
    testimony.published_at = None
    testimony.save(
        update_fields=["archived_revision", "state", "public_id", "published_at"]
    )
    calls: list[ParentalRestriction] = []
    with pytest.raises(ErasureUnavailable):
        withdraw_parental_authorization(
            "receipt", baseline_id, timezone.now(), calls.append
        )
    consent.refresh_from_db()
    assert consent.parent_withdrawal_token_hash == sha256(b"receipt").hexdigest()
    assert calls == []
    assert not WithdrawalRequest.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_competing_uses_of_same_receipt_verify_once() -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import connections

    testimony, _, _, _ = make_case(False)
    baseline_id = testimony.archived_revision_id
    assert baseline_id is not None
    barrier = Barrier(2)

    def attempt() -> str:
        try:
            barrier.wait(timeout=5)
            withdraw_parental_authorization(
                "receipt", baseline_id, timezone.now(), lambda _: None
            )
            return "accepted"
        except InvalidConfirmation:
            return "refused"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: attempt(), range(2)))
    assert sorted(outcomes) == ["accepted", "refused"]
    assert WithdrawalRequest.objects.count() == 1


def test_receipt_confirmation_refuses_a_baseline_changed_since_preview() -> None:
    testimony, consent, parent_release, _ = make_case(False)
    old_revision_id = testimony.archived_revision_id
    assert old_revision_id is not None
    newer = Revision.objects.create(
        testimony=testimony,
        sequence=2,
        state="approved",
        body="Later",
        language="en",
        submitted_at=timezone.now(),
    )
    testimony.archived_revision = newer
    testimony.save(update_fields=["archived_revision"])
    calls: list[ParentalRestriction] = []
    with pytest.raises(InvalidConfirmation):
        withdraw_parental_authorization(
            "receipt", old_revision_id, timezone.now(), calls.append
        )
    consent.refresh_from_db()
    parent_release.refresh_from_db()
    assert consent.parent_withdrawal_token_hash == sha256(b"receipt").hexdigest()
    assert parent_release.state == "published"
    assert not calls
