"""Compose expiry and its required contributor message in one transaction."""

from collections.abc import Callable
from datetime import datetime

from django.db import transaction

from core.domain import OperationRefused
from core.models import Testimony
from core.operations import expire_parental_request
from notifications.service import queue_outcome
from privacy_service.models import EditionGate


@transaction.atomic
def expire_and_notify(
    testimony_id: int,
    request_id: int,
    now: datetime,
    *,
    dispatch: Callable[[int], None],
) -> str:
    """Recheck a due request under the shared lock and persist its outcome message.

    Returned candidates expire without a message. For an edit of a previously
    published testimony, the request deletion and contributor notification intent
    commit together. Never-published erasure remains refused by the core operation
    until independently durable recovery is available. If message creation fails,
    the expiry rolls back too. No parent address or token enters the message.
    """
    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    account = testimony.account
    if account is None:
        raise OperationRefused("contributor unavailable for expiry notification")
    outcome = expire_parental_request(testimony_id, request_id, now)
    if outcome == "edit-request-expired":
        queue_outcome(
            account.pk, account.locale, "parental_expired_edit", now, dispatch=dispatch
        )
    return outcome
