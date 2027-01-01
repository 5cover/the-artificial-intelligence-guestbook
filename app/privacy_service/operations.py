"""Verification and edition activation share one serialization boundary."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe

from django.db import transaction

from accounts.authentication import lock_email
from accounts.models import SignInToken
from core.identification import record_identification
from core.models import (
    Account,
    ConsentRecord,
    Revision,
    Testimony,
)
from core.protection import is_protected, set_protection
from privacy_service.models import (
    EditionGate,
    EditionRelease,
    WithdrawalConfirmation,
    WithdrawalRequest,
)


class InvalidConfirmation(Exception):
    """The supplied confirmation does not authorize the displayed request."""


class UnsafeRelease(Exception):
    """An edition cannot be activated with its current membership."""


class ErasureUnavailable(Exception):
    """A requested erasure is unverified, blocked, or not supported here."""


@dataclass(frozen=True)
class RequestTarget:
    request_id: int
    testimony_id: int | None
    scope: str
    account_id: int | None = None


@dataclass(frozen=True)
class ReleaseArtifact:
    """The exact package and edition identity to verify before activation."""

    edition_id: str
    digest: str
    package_path: str


def request_withdrawal(
    account_id: int,
    testimony_id: int,
    scope: str,
    now: datetime,
) -> tuple[RequestTarget, str]:
    """Record an unverified request and issue a proof bound to its exact scope.

    The calling entry point authenticates the account. This operation checks its
    ownership of the locked testimony. The caller sends the returned token to its
    verified account email; the raw token is never stored. A request by itself
    does not block access or authorize erasure. Delivery failure leaves the
    recorded request unverified, and a new proof must be issued separately.
    """
    if scope not in {"testimony", "account"}:
        raise ValueError("unsupported self-service withdrawal scope")
    token = token_urlsafe(32)
    with transaction.atomic():
        testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
        if testimony.state == "withdrawn" or testimony.account_id != account_id:
            raise InvalidConfirmation
        request = WithdrawalRequest.objects.create(
            testimony=testimony,
            account_id=account_id if scope == "account" else None,
            target_testimony_id=testimony.pk,
            target_account_id=account_id if scope == "account" else None,
            scope=scope,
            requested_at=now,
        )
        WithdrawalConfirmation.objects.create(
            request=request,
            testimony=testimony,
            account_id=account_id if scope == "account" else None,
            scope=scope,
            token_hash=sha256(token.encode("utf-8")).hexdigest(),
            expires_at=now + timedelta(minutes=15),
        )
        return RequestTarget(
            request.pk, testimony.pk, scope, account_id if scope == "account" else None
        ), token


def request_account_closure(
    account_id: int, now: datetime
) -> tuple[RequestTarget, str]:
    """Record an account closure request, including for accounts without testimony.

    The caller authenticates the account and sends the proof to its current email.
    The proof is bound to the exact account and linked testimony at issuance.
    """
    token = token_urlsafe(32)
    with transaction.atomic():
        account = Account.objects.select_for_update().get(pk=account_id)
        testimony = Testimony.objects.filter(account=account).first()
        request = WithdrawalRequest.objects.create(
            testimony=testimony,
            account=account,
            target_testimony_id=testimony.pk if testimony else None,
            target_account_id=account.pk,
            scope="account",
            requested_at=now,
        )
        WithdrawalConfirmation.objects.create(
            request=request,
            testimony=testimony,
            account=account,
            scope="account",
            token_hash=sha256(token.encode("utf-8")).hexdigest(),
            expires_at=now + timedelta(minutes=15),
        )
        return RequestTarget(
            request.pk, testimony.pk if testimony else None, "account", account.pk
        ), token


def verify_withdrawal(
    target: RequestTarget,
    token: str,
    now: datetime,
    record_restriction: Callable[[RequestTarget], None],
) -> None:
    """Verify exact request and atomically block live and hosted exposure.

    The target must be the one displayed before confirmation. The caller supplies
    an independently durable journal writer; if it fails, verification rolls back.
    A journal record alone does not prove that the database transaction committed.
    This operation does not erase content or assert completion of external effects.
    The gate must be provisioned as row 1 before these operations are available.
    """
    token_hash = sha256(token.encode("utf-8")).hexdigest()
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        account = None
        if target.scope == "account" and target.account_id is not None:
            account = (
                Account.objects.select_for_update().filter(pk=target.account_id).first()
            )
        testimony = None
        if target.testimony_id is not None:
            testimony = (
                Testimony.objects.select_for_update()
                .filter(pk=target.testimony_id)
                .first()
            )
        if target.scope == "testimony" and testimony is None:
            raise InvalidConfirmation
        if target.scope == "account" and (
            account is None
            or (testimony is not None and testimony.account_id != account.pk)
            or (
                testimony is None and Testimony.objects.filter(account=account).exists()
            )
        ):
            raise InvalidConfirmation
        request = (
            WithdrawalRequest.objects.select_for_update()
            .filter(
                pk=target.request_id,
                testimony=testimony,
                account=account,
                scope=target.scope,
                verified_at__isnull=True,
            )
            .first()
        )
        if request is None or target.scope not in {"testimony", "account"}:
            raise InvalidConfirmation
        proof = (
            WithdrawalConfirmation.objects.select_for_update()
            .filter(
                request=request,
                testimony=testimony,
                account=account,
                scope=target.scope,
                token_hash=token_hash,
                consumed_at__isnull=True,
                expires_at__gt=now,
            )
            .first()
        )
        if proof is None:
            raise InvalidConfirmation
        record_restriction(target)
        if testimony is not None:
            set_protection(testimony.pk, "withdrawal", request.pk)
            EditionRelease.objects.filter(
                membership__testimony=testimony, state="published"
            ).update(state="blocked")
        proof.consumed_at = now
        proof.save(update_fields=["consumed_at"])
        request.verified_at = now
        request.blocked = True
        request.save(update_fields=["verified_at", "blocked"])


def _erase_published_payload(testimony: Testimony, now: datetime) -> None:
    """Clear a published testimony under the gate, retaining its tombstone.

    Callers lock the gate and testimony, block hosted editions and prepare the
    independent erasure instruction before invoking this helper.
    """
    for release in EditionRelease.objects.filter(
        membership__testimony=testimony, frozen_snapshot__isnull=False
    ):
        snapshot = release.frozen_snapshot
        if not isinstance(snapshot, dict) or not isinstance(
            snapshot.get("testimonies"), list
        ):
            raise ErasureUnavailable("invalid frozen edition snapshot")
        entries = snapshot["testimonies"]
        if not all(isinstance(entry, dict) for entry in entries):
            raise ErasureUnavailable("invalid frozen edition testimony")
        snapshot["testimonies"] = [
            entry for entry in entries if entry.get("public_id") != testimony.public_id
        ]
        release.frozen_snapshot = snapshot
        release.save(update_fields=["frozen_snapshot"])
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
    ConsentRecord.objects.filter(testimony=testimony).update(
        revision=None,
        declared_age_band=None,
        consent_locale=None,
        parent_withdrawal_token_hash=None,
    )
    WithdrawalConfirmation.objects.filter(testimony=testimony).delete()
    Revision.objects.filter(testimony=testimony).delete()


def erase_published_testimony(
    request_id: int,
    now: datetime,
    prepare_erasure: Callable[[RequestTarget], None],
    confirm_erasure: Callable[[RequestTarget], None],
) -> None:
    """Erase a verified published testimony and durably confirm its replay record.

    The request must be verified and blocked. Edition activation and erasure use
    the same gate; an active legal hold defers erasure. `prepare_erasure` must
    durably record an idempotent replay instruction outside the database before
    any content is cleared. A failed prepare rolls back every database change.

    Once the tombstone commits, `confirm_erasure` must durably acknowledge that
    exact operation. If that call fails or the process crashes, the testimony
    remains blocked and `erasure_committed_at` remains set; retrying this
    operation resumes confirmation without erasing a second time. Neither step
    marks the entire withdrawal complete or claims hosted copies are corrected.
    The callbacks are boundary contracts, not implementations of a journal.

    This operation handles testimony withdrawal only. Account closure and
    never-published cancellation have different evidence and deletion rules.
    """
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        request = WithdrawalRequest.objects.select_for_update().get(pk=request_id)
        if (
            request.scope != "testimony"
            or request.verified_at is None
            or not request.blocked
            or request.testimony_id is None
        ):
            raise ErasureUnavailable
        testimony = Testimony.objects.select_for_update().get(pk=request.testimony_id)
        target = RequestTarget(request.pk, testimony.pk, request.scope)
        if request.journal_confirmed_at is not None:
            return
        if request.erasure_committed_at is None:
            if (
                testimony.active_legal_hold_id is not None
                or testimony.public_id is None
            ):
                raise ErasureUnavailable
            if testimony.state not in {"published", "awaiting-edit"}:
                raise ErasureUnavailable
            if testimony.account is None:
                raise ErasureUnavailable
            prepare_erasure(target)
            account_email = testimony.account.email
            _erase_published_payload(testimony, now)
            request.public_id = testimony.public_id
            request.erasure_committed_at = now
            request.save(update_fields=["public_id", "erasure_committed_at"])
            record_identification("delete", account_email, now)

    confirm_erasure(target)
    with transaction.atomic():
        request = WithdrawalRequest.objects.select_for_update().get(pk=request_id)
        if request.journal_confirmed_at is None:
            request.journal_confirmed_at = now
            request.save(update_fields=["journal_confirmed_at"])


def _erase_account_payload(
    account: Account, testimony: Testimony | None, now: datetime
) -> str | None:
    """Erase a locked account and its locked testimony after journal preparation.

    The caller holds the edition gate and applicable account/testimony locks,
    has checked any legal hold, and blocks affected hosted releases. Evidence
    timestamps are the original domain event time, including on restore.
    """
    public_id = None
    if testimony is not None and testimony.public_id is not None:
        if testimony.state not in {"published", "awaiting-edit"}:
            raise ErasureUnavailable
        public_id = testimony.public_id
        _erase_published_payload(testimony, now)
    elif testimony is not None:
        if testimony.state != "submitted":
            raise ErasureUnavailable
        WithdrawalConfirmation.objects.filter(testimony=testimony).delete()
        WithdrawalRequest.objects.filter(testimony=testimony).update(testimony=None)
        ConsentRecord.objects.filter(testimony=testimony).delete()
        Revision.objects.filter(testimony=testimony).delete()
        testimony.delete()
    if account.has_contributed:
        record_identification("delete", account.email, now)
        record_identification(
            "account", account.email, now, account_created_at=account.created_at
        )
    SignInToken.objects.filter(email=account.email).delete()
    WithdrawalConfirmation.objects.filter(account=account).delete()
    account.delete()
    return public_id


def close_account(
    request_id: int,
    now: datetime,
    prepare_erasure: Callable[[RequestTarget], None],
    confirm_erasure: Callable[[RequestTarget], None],
) -> None:
    """Apply a verified account closure and independently confirm its journal.

    The operation locks the edition gate, the normalized email, the account and
    testimony, then rechecks the exact verified request. A legal hold prevents
    both testimony erasure and account deletion. The prepared instruction must
    be independently durable before destructive changes commit. A failed commit
    leaves the account and testimony intact; failed journal confirmation leaves
    the committed erasure recorded for an idempotent confirmation retry.

    Existing sign-in links are deleted under the same email lock used to issue
    and redeem them. A new request after closure may create a new account. This
    operation records the local erasure stage, not completion of hosted edition
    corrections or external notifications.
    """
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        initial = WithdrawalRequest.objects.filter(pk=request_id).first()
        if initial is None or initial.scope != "account":
            raise ErasureUnavailable
        target = RequestTarget(
            initial.pk,
            initial.target_testimony_id,
            "account",
            initial.target_account_id,
        )
        if target.account_id is None:
            raise ErasureUnavailable
        if initial.erasure_committed_at is None:
            address = (
                Account.objects.filter(pk=target.account_id)
                .values_list("email", flat=True)
                .first()
            )
            if address is None:
                raise ErasureUnavailable
            lock_email(address)
            account = (
                Account.objects.select_for_update()
                .filter(pk=target.account_id, email=address)
                .first()
            )
            if account is None:
                raise ErasureUnavailable
            testimony = (
                Testimony.objects.select_for_update().filter(account=account).first()
            )
            request = WithdrawalRequest.objects.select_for_update().get(pk=request_id)
            if (
                request.scope != "account"
                or request.verified_at is None
                or not request.blocked
                or request.target_account_id != account.pk
                or request.target_testimony_id != (testimony.pk if testimony else None)
                or request.erasure_committed_at is not None
            ):
                raise ErasureUnavailable
            if testimony is not None and (
                testimony.active_legal_hold_id is not None
                or not account.has_contributed
            ):
                raise ErasureUnavailable
            if testimony is not None and testimony.state not in {
                "submitted",
                "published",
                "awaiting-edit",
            }:
                raise ErasureUnavailable
            prepare_erasure(target)
            request.public_id = _erase_account_payload(account, testimony, now)
            request.erasure_committed_at = now
            request.save(update_fields=["public_id", "erasure_committed_at"])
        else:
            request = WithdrawalRequest.objects.select_for_update().get(pk=request_id)
            if request.verified_at is None or not request.blocked:
                raise ErasureUnavailable
            if request.journal_confirmed_at is not None:
                return

    confirm_erasure(target)
    with transaction.atomic():
        request = WithdrawalRequest.objects.select_for_update().get(pk=request_id)
        if request.journal_confirmed_at is None:
            request.journal_confirmed_at = now
            request.save(update_fields=["journal_confirmed_at"])


def activate_edition(
    release_id: int,
    verify_artifact: Callable[[ReleaseArtifact], None],
    record_release: Callable[[ReleaseArtifact], None],
) -> None:
    """Publish an already validated and signed release if members remain eligible.

    The artifact verifier must reject missing, incorrectly digested or unsigned
    bytes. The release recorder must durably record that exact identity and digest
    independently of the database. Both run before the published state is written;
    an exception leaves the candidate unavailable. The recorder can succeed before
    a later rollback: a receipt reserves an identity, not proof of publication.
    The gate prevents withdrawal from committing between the eligibility check
    and registry change. The external callbacks are required dependencies, not
    proof by themselves that the storage and signature checks are implemented.
    """
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        release = EditionRelease.objects.select_for_update().get(pk=release_id)
        if release.state != "candidate":
            raise UnsafeRelease
        if (
            release.digest is None
            or len(release.digest) != 128
            or any(character not in "0123456789abcdef" for character in release.digest)
            or not release.package_path
        ):
            raise UnsafeRelease
        for member in release.membership.select_related("testimony", "revision"):
            testimony = member.testimony
            if (
                testimony.state != "published"
                or member.revision is None
                or member.revision.testimony_id != testimony.pk
                or testimony.active_legal_hold_id is not None
                or testimony.contributor_hiding is not None
                or testimony.archived_revision_id != member.revision_id
                or is_protected(testimony.pk)
            ):
                raise UnsafeRelease
        artifact = ReleaseArtifact(
            release.edition_id, release.digest, release.package_path
        )
        verify_artifact(artifact)
        record_release(artifact)
        release.state = "published"
        release.save(update_fields=["state"])
