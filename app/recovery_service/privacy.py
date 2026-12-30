"""Compose withdrawal verification with its independent recovery evidence."""

from datetime import datetime
from typing import Literal

from core.models import Testimony
from privacy_service.models import EditionRelease
from privacy_service.operations import RequestTarget, verify_withdrawal
from recovery_service.restrictions import RecoveryRestrictions, RestrictionTarget


def verify_withdrawal_with_journal(
    target: RequestTarget,
    token: str,
    now: datetime,
    journal: RecoveryRestrictions,
) -> None:
    """Verify one exact proof and prepare its protective replay instruction.

    Verification holds the edition gate and target rows while the instruction is
    prepared, so its baseline and edition membership cannot race activation.
    Failure before database commit leaves the proof unconsumed. A failed journal
    confirmation after commit cannot undo verification: the request remains
    blocked and the prepared-only evidence requires recovery adjudication.
    This does not erase content or certify hosted copies have been removed.
    """

    def prepare(selected: RequestTarget) -> None:
        testimony = (
            Testimony.objects.get(pk=selected.testimony_id)
            if selected.testimony_id is not None
            else None
        )
        revision_id = testimony.archived_revision_id if testimony else None
        if testimony is not None and revision_id is None:
            revision_id = (
                testimony.revisions.order_by("-sequence")
                .values_list("id", flat=True)
                .first()
            )
            if revision_id is None:
                raise ValueError("testimony has no revision to protect")
        editions = (
            tuple(
                EditionRelease.objects.filter(membership__testimony=testimony)
                .exclude(state="superseded")
                .order_by("edition_id")
                .values_list("edition_id", flat=True)
                .distinct()
            )
            if testimony is not None
            else ()
        )
        scope: Literal["testimony", "account"]
        if selected.scope == "testimony":
            scope = "testimony"
        elif selected.scope == "account":
            scope = "account"
        else:
            raise ValueError("unsupported withdrawal scope")
        journal.prepare(
            RestrictionTarget(
                testimony_id=selected.testimony_id,
                revision_id=revision_id,
                request_id=selected.request_id,
                scope=scope,
                edition_ids=editions,
                account_id=selected.account_id,
            )
        )

    verify_withdrawal(target, token, now, prepare)
