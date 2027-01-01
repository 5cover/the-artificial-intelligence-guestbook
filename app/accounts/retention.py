"""Safe ephemeral-data portion of the daily retention schedule."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from django.contrib.sessions.models import Session
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import SignInToken
from accounts.rate_limits import expire_rate_limits


@dataclass(frozen=True)
class EphemeralCleanup:
    sign_in_tokens: int
    rate_limit_events: int
    sessions: int


@transaction.atomic
def expire_ephemeral_data(now: datetime) -> EphemeralCleanup:
    """Remove only expired/consumed ephemeral records in one transaction.

    Live sign-in proofs and rate-limit events inside their own counting windows
    are preserved. Database row locks serialize deletion with token redemption.
    No account, testimony, consent, moderation or identification record is
    deleted. Failure rolls back all three cleanup counts and deletions.
    """
    if timezone.is_naive(now):
        raise ValueError("a timezone-aware instant is required")
    tokens, _ = SignInToken.objects.filter(
        Q(used_at__isnull=False) | Q(expires_at__lte=now)
    ).delete()
    rate_limits = expire_rate_limits(now)
    sessions, _ = Session.objects.filter(expire_date__lte=now).delete()
    return EphemeralCleanup(tokens, rate_limits, sessions)


@dataclass(frozen=True)
class ParentalExpiryRun:
    expired: int
    deferred: int


def expire_due_parental_requests(
    now: datetime, *, dispatch: Callable[[int], None]
) -> ParentalExpiryRun:
    """Select due work, then recheck each request and its restrictions under lock.

    Each supported expiry commits separately with its outcome message. Stale,
    held, appealed or recovery-gated candidates are deferred for a later run.
    Unexpected failures stop the job rather than claiming the schedule succeeded.
    """
    from core.domain import OperationRefused
    from core.models import ParentalRequest, Testimony
    from notifications.parental_expiry import expire_and_notify

    if timezone.is_naive(now):
        raise ValueError("a timezone-aware instant is required")
    due = list(
        ParentalRequest.objects.filter(expires_at__lte=now).values_list(
            "revision__testimony_id", "pk"
        )
    )
    expired = 0
    deferred = 0
    for testimony_id, request_id in due:
        try:
            expire_and_notify(testimony_id, request_id, now, dispatch=dispatch)
        except (OperationRefused, Testimony.DoesNotExist):
            deferred += 1
        else:
            expired += 1
    return ParentalExpiryRun(expired, deferred)
