"""Moderator decisions applied to a locked testimony and its exact revision."""

from collections.abc import Callable
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from backoffice.cases import (
    close_review_requests,
    register_review_request,
    review_request_pending,
)
from core.models import ModerationRecord, OperatorCase, ParentalRequest, Testimony
from core.operations import OperationRefused, _current, _moderation_notice_visibility
from core.protection import is_protected
from core.review_eligibility import require_review_authorization
from privacy_service.models import EditionGate


def _decision_details(moderator: str, reason: str, note: str | None) -> None:
    if not moderator.strip() or len(moderator) > 100:
        raise OperationRefused("moderator required")
    if not reason.strip() or len(reason) > 1000:
        raise OperationRefused("rule and guidance required")
    if note is not None and len(note) > 5000:
        raise OperationRefused("moderator note too long")


@transaction.atomic
def return_candidate(
    testimony_id: int,
    revision_id: int,
    moderator: str,
    reason: str,
    note: str | None,
    *,
    hide_baseline: bool,
    prepare_hide: Callable[[int, int], None],
    dispatch: Callable[[int], None],
) -> ModerationRecord:
    """Return the exact current candidate with guidance and a pending statement.

    A safe published baseline stays selected unless `hide_baseline` is chosen.
    Hiding requires a durable independent instruction before the database commit;
    failure leaves the revision and record unchanged. All decisions serialize on
    the testimony row, so a newer candidate cannot inherit an old return. The
    caller authenticates and authorizes the moderator and supplies the writer.
    """
    _decision_details(moderator, reason, note)
    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    revision = _current(testimony, revision_id)
    if revision.state != "pending":
        raise OperationRefused("candidate already reviewed")
    require_review_authorization(revision)
    if hide_baseline and testimony.state != "published":
        raise OperationRefused("no published baseline to hide")
    if hide_baseline:
        if testimony.archived_revision_id is None:
            raise OperationRefused("published baseline missing")
        prepare_hide(testimony.pk, testimony.archived_revision_id)
        testimony.state = "awaiting-edit"
        testimony.save(update_fields=["state"])
    now = timezone.now()
    record = ModerationRecord.objects.create(
        testimony=testimony,
        revision=revision,
        decision="return-and-hide" if hide_baseline else "return",
        actor=moderator,
        decided_at=now,
        reason=reason,
        note=note,
    )
    revision.state = "returned"
    revision.reviewed_at = now
    revision.review_record = record
    revision.save(update_fields=["state", "reviewed_at", "review_record"])
    ParentalRequest.objects.filter(revision=revision).delete()
    from notifications.service import queue_moderation_statement

    assert testimony.account is not None
    queue_moderation_statement(
        record.pk,
        testimony.account.pk,
        testimony.account.locale,
        now,
        visible_at_decision=_moderation_notice_visibility(testimony),
        dispatch=dispatch,
    )
    return record


@transaction.atomic
def open_hold(
    testimony_id: int,
    moderator: str,
    reason: str,
    note: str | None,
    prepare_hold: Callable[[int], None],
) -> ModerationRecord:
    """Block access under a recorded legal hold without changing the baseline.

    The caller authenticates the moderator, establishes protocol authority and
    supplies the durable restore instruction. The testimony lock serializes holds
    with review and withdrawal. The independent write happens before the commit:
    failure cannot leave a live hold unrecorded in the restore instructions,
    although a rolled-back transaction may leave a conservative instruction.
    """
    _decision_details(moderator, reason, note)
    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    if testimony.state == "withdrawn" or testimony.active_legal_hold_id is not None:
        raise OperationRefused("hold not available")
    prepare_hold(testimony.pk)
    record = ModerationRecord.objects.create(
        testimony=testimony,
        decision="quarantine",
        statement_status="withheld",
        actor=moderator,
        decided_at=timezone.now(),
        reason=reason,
        note=note,
    )
    testimony.active_legal_hold = record
    testimony.save(update_fields=["active_legal_hold"])
    return record


@transaction.atomic
def schedule_refusal(
    testimony_id: int,
    revision_id: int,
    moderator: str,
    reason: str,
    note: str | None,
    *,
    dispatch: Callable[[int], None],
) -> ModerationRecord:
    """Schedule refusal of an exact never-published candidate after 37 days.

    This records the decision and a pending statement without erasing content.
    While scheduled, edit, approval and parent-confirmation operations must all
    refuse that testimony under the same lock. No public ID is assigned.
    A separate executor must check open appeals before performing erasure.
    """
    from datetime import timedelta

    _decision_details(moderator, reason, note)
    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    revision = _current(testimony, revision_id)
    if testimony.state != "submitted" or testimony.public_id is not None:
        raise OperationRefused("refusal requires a never-published submission")
    if revision.state != "pending":
        raise OperationRefused("candidate already reviewed")
    require_review_authorization(revision)
    if ModerationRecord.objects.filter(testimony=testimony, state="scheduled").exists():
        raise OperationRefused("a decision is already scheduled")
    now = timezone.now()
    record = ModerationRecord.objects.create(
        testimony=testimony,
        revision=revision,
        decision="refuse",
        actor=moderator,
        decided_at=now,
        reason=reason,
        note=note,
        state="scheduled",
        effect_due_at=now + timedelta(days=37),
    )
    from notifications.service import queue_moderation_statement

    assert testimony.account is not None
    queue_moderation_statement(
        record.pk,
        testimony.account.pk,
        testimony.account.locale,
        now,
        visible_at_decision=_moderation_notice_visibility(testimony),
        dispatch=dispatch,
    )
    return record


@transaction.atomic
def register_appeal(
    testimony_id: int,
    decision_id: int,
    moderator: str,
    received_at: datetime,
    request_reference: str,
) -> OperatorCase:
    """Register a received review request before any scheduled effect executes.

    The caller records the actual receipt time and a content-free reference.
    The common testimony lock orders registration against effect execution.
    Executors must check for open or waiting appeal cases while holding it.
    """
    if not moderator.strip() or len(moderator) > 100:
        raise OperationRefused("moderator required")
    if not request_reference.strip() or len(request_reference) > 200:
        raise OperationRefused("request reference required")
    if timezone.is_naive(received_at) or received_at > timezone.now():
        raise OperationRefused("invalid receipt time")
    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    decision = ModerationRecord.objects.filter(
        pk=decision_id, testimony=testimony, state="scheduled"
    ).first()
    if decision is None:
        raise OperationRefused("no scheduled decision")
    return register_review_request(
        testimony_id=testimony.pk,
        public_id=testimony.public_id,
        revision_id=decision.revision_id,
        received_at=received_at,
        recorded_at=timezone.now(),
        actor=moderator,
        reference=request_reference,
    )


@transaction.atomic
def cancel_scheduled_decision(
    testimony_id: int, decision_id: int, moderator: str, reason: str
) -> None:
    """Cancel a scheduled effect and close its open review cases atomically.

    This restores review eligibility, not public access. It cannot undo an
    already-applied deletion. The reason is recorded on each affected appeal.
    """
    _decision_details(moderator, reason, None)
    if len(reason) > 200:
        raise OperationRefused("cancellation reference too long")
    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    decision = ModerationRecord.objects.filter(
        pk=decision_id, testimony=testimony, state="scheduled"
    ).first()
    if decision is None:
        raise OperationRefused("scheduled decision unavailable")
    now = timezone.now()
    decision.state = "cancelled"
    decision.save(update_fields=["state"])
    close_review_requests(
        testimony_id=testimony.pk,
        public_id=testimony.public_id,
        revision_id=decision.revision_id,
        at=now,
        actor=moderator,
        reason=reason,
    )


@transaction.atomic
def apply_due_refusal(
    testimony_id: int,
    decision_id: int,
    now: datetime,
    prepare_erasure: Callable[[int, int], None],
) -> None:
    """Erase a due refused submission, or leave everything unchanged on refusal.

    The operator supplies an independent durable prepare instruction keyed by
    testimony and decision IDs. The common testimony lock orders this operation
    against appeal registration and protective holds. A pending statement,
    unfinished appeal, hold, withdrawal or premature date prevents erasure.
    Once committed, the decision remains with no content reference and requires
    a separate recovery-journal confirmation; this is not full completion.
    """
    from core.models import ConsentRecord

    if timezone.is_naive(now):
        raise OperationRefused("timezone-aware instant required")
    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    decision = ModerationRecord.objects.filter(
        pk=decision_id, testimony=testimony, decision="refuse", state="scheduled"
    ).first()
    if (
        decision is None
        or decision.effect_due_at is None
        or decision.effect_due_at > now
    ):
        raise OperationRefused("refusal is not due")
    if testimony.state != "submitted" or testimony.public_id is not None:
        raise OperationRefused("not a never-published submission")
    if testimony.active_legal_hold_id is not None or is_protected(testimony.pk):
        raise OperationRefused("testimony unavailable")
    if review_request_pending(testimony.pk):
        raise OperationRefused("appeal is open")
    if decision.statement_status == "pending":
        raise OperationRefused("statement outcome pending")
    prepare_erasure(testimony.pk, decision.pk)
    decision.state = "applied"
    decision.effect_target_id = testimony.pk
    decision.recovery_status = "confirmation-needed"
    decision.save(update_fields=["state", "effect_target_id", "recovery_status"])
    ConsentRecord.objects.filter(testimony=testimony).delete()
    testimony.revisions.all().delete()
    testimony.delete()


def confirm_refusal_recovery(
    decision_id: int, confirm_erasure: Callable[[int, int], None]
) -> None:
    """Confirm an applied erasure once; an uncertain result needs investigation.

    Persist an uncertain marker before the external call. A crash or exception
    there is never automatically retried, because it may already have succeeded.
    The writer must confirm the same testimony and decision prepared earlier.
    """
    from django.db import connection

    if connection.in_atomic_block:
        raise RuntimeError("recovery confirmation requires independent commits")
    with transaction.atomic():
        decision = ModerationRecord.objects.select_for_update().get(pk=decision_id)
        if (
            decision.decision != "refuse"
            or decision.state != "applied"
            or decision.effect_target_id is None
            or decision.recovery_status != "confirmation-needed"
        ):
            raise OperationRefused("recovery confirmation unavailable")
        target_id = decision.effect_target_id
        decision.recovery_status = "confirmation-unknown"
        decision.save(update_fields=["recovery_status"])
    confirm_erasure(target_id, decision_id)
    with transaction.atomic():
        decision = ModerationRecord.objects.select_for_update().get(pk=decision_id)
        if decision.recovery_status != "confirmation-unknown":
            raise OperationRefused("recovery status changed")
        decision.recovery_status = "confirmed"
        decision.save(update_fields=["recovery_status"])
