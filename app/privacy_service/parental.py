"""Verification and protective effects for a parent's withdrawal receipt."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from typing import Literal

from django.db import transaction

from core.models import ConsentRecord, Testimony
from core.protection import set_protection
from privacy_service.models import EditionGate, EditionRelease, WithdrawalRequest
from privacy_service.operations import ErasureUnavailable, InvalidConfirmation


@dataclass(frozen=True)
class ParentalRestriction:
    """The precise protection independently recorded before a request commits."""

    request_id: int
    testimony_id: int
    revision_id: int | None
    scope: Literal["testimony", "parental-editions-only"]
    edition_ids: tuple[str, ...]


def withdraw_parental_authorization(
    token: str,
    expected_revision_id: int,
    now: datetime,
    record_restriction: Callable[[ParentalRestriction], None],
) -> ParentalRestriction:
    """Verify one receipt and protect its exact testimony and affected editions.

    The displayed baseline must still match expected_revision_id under the lock.
    The edition gate serializes this operation with publication and release. A
    current self-consented baseline remains public: only published editions that
    captured a parental-path revision are blocked. Otherwise the verified request
    blocks the testimony and all published editions containing it. The receipt is
    consumed and its authorization ceases to support standing parental consent.

    The supplied callback must independently and durably record the exact
    restriction before database commit. If it raises, the request, receipt and
    release states roll back. An independently recorded restriction alone is not
    evidence of database commit. This operation initiates protection, not erasure,
    edition correction, notification or completion of a privacy request.
    """
    token_hash = sha256(token.encode("utf-8")).hexdigest()
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        testimony_id = (
            ConsentRecord.objects.filter(parent_withdrawal_token_hash=token_hash)
            .values_list("testimony_id", flat=True)
            .first()
        )
        if testimony_id is None:
            raise InvalidConfirmation
        testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
        consent = (
            ConsentRecord.objects.select_for_update()
            .filter(
                testimony=testimony,
                parent_withdrawal_token_hash=token_hash,
                parental_consent_at__isnull=False,
            )
            .first()
        )
        if consent is None or testimony.state == "withdrawn":
            raise InvalidConfirmation
        baseline = testimony.archived_revision
        if baseline is None:
            raise ErasureUnavailable(
                "no durable restriction target for unpublished testimony"
            )
        if baseline.pk != expected_revision_id:
            raise InvalidConfirmation
        self_consented = (
            baseline is not None
            and ConsentRecord.objects.filter(
                revision=baseline, declared_age_band="16-or-over"
            ).exists()
        )
        scope: Literal["testimony", "parental-editions-only"] = (
            "parental-editions-only" if self_consented else "testimony"
        )
        releases = EditionRelease.objects.filter(
            membership__testimony=testimony, state="published"
        )
        if self_consented:
            releases = releases.filter(membership__consent_path="parental")
        edition_ids = tuple(
            releases.order_by("edition_id").values_list("edition_id", flat=True)
        )
        privacy_request = WithdrawalRequest.objects.create(
            testimony=testimony,
            target_testimony_id=testimony.pk,
            public_id=testimony.public_id,
            scope="other" if self_consented else "testimony",
            request_summary="Parental authorization withdrawn; correct parental-path editions."
            if self_consented
            else None,
            requested_at=now,
            verified_at=now,
            blocked=not self_consented,
        )
        restriction = ParentalRestriction(
            privacy_request.pk, testimony.pk, baseline.pk, scope, edition_ids
        )
        record_restriction(restriction)
        if not self_consented:
            set_protection(testimony.pk, "withdrawal", privacy_request.pk)
        releases.update(state="blocked")
        consent.parent_withdrawal_token_hash = None
        consent.save(update_fields=["parent_withdrawal_token_hash"])
        return restriction
