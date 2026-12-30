"""Report intake and confirmation; reports never modify testimony visibility."""

import re
from datetime import datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe

from django.conf import settings
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from accounts.rate_limits import consume_report_limit
from archive_service.projection import public_status
from core.models import OperatorCase, Testimony
from privacy_service.models import EditionGate
from reports.models import Notice, PendingReport

_PRIORITIES = {
    "csam": "urgent",
    "threat": "urgent",
    "doxxing": "urgent",
    "about-me": "high",
    "impersonation": "high",
    "secrets": "high",
    "defamation": "normal",
    "other-illegal": "normal",
    "harassment": "normal",
    "spam": "low",
    "other": "low",
}
_DEADLINE = {
    "urgent": timedelta(days=1),
    "high": timedelta(days=3),
    "normal": timedelta(days=7),
    "low": timedelta(days=30),
}


class ReportRefused(Exception):
    """The notice or its proof is invalid, expired or no longer available."""


def _accept(
    testimony: Testimony,
    *,
    email: str | None,
    locale: str,
    reason: str,
    grounds: str,
    received_at: datetime,
    confirmed_at: datetime | None,
) -> Notice:
    """Create a notice and its case while the caller holds the testimony lock."""
    from notifications.service import queue_notice_effects

    priority = _PRIORITIES[reason]
    deadline = received_at + _DEADLINE[priority]
    case = None
    if email is not None:
        case = (
            OperatorCase.objects.filter(
                kind="report",
                target_testimony=testimony,
                state__in=["open", "waiting"],
                notices__notifier_contact__iexact=email,
            )
            .distinct()
            .first()
        )
    if case is None:
        case = OperatorCase.objects.create(
            kind="report",
            target_testimony=testimony,
            target_public_id=testimony.public_id,
            opened_at=received_at,
            deadline_at=deadline,
        )
    elif case.deadline_at is None or deadline < case.deadline_at:
        case.deadline_at = deadline
        case.save(update_fields=["deadline_at"])
    assert testimony.public_id is not None
    notice = Notice.objects.create(
        case=case,
        received_at=received_at,
        reason=reason,
        priority=priority,
        confirmed_at=confirmed_at,
        testimony_public_id=testimony.public_id,
        notifier_contact=email,
        reply_locale=locale if email else None,
        grounds=grounds,
    )
    queue_notice_effects(notice, timezone.now())
    return notice


@transaction.atomic
def submit_report(
    public_id: str,
    reason: str,
    grounds: str,
    locale: str,
    email: str | None,
    remote_ip: str,
    now: datetime,
) -> str | None:
    """Accept anonymous CSAM reports or issue one email-confirmation proof.

    IP abuse counting and the pending record or anonymous notice commit together.
    No report changes access. Raw proof leaves only through the caller's email
    handoff; an unconfirmed pending report is never exposed to moderation.
    """
    if timezone.is_naive(now) or locale not in {"en", "fr"}:
        raise ReportRefused("invalid report")
    if (
        not re.fullmatch(r"[1-9][0-9]*", public_id, re.ASCII)
        or reason not in _PRIORITIES
    ):
        raise ReportRefused("invalid report")
    if not grounds.strip() or len(grounds) > 5000:
        raise ReportRefused("report grounds required")
    if email is None:
        if reason != "csam":
            raise ReportRefused("email confirmation required")
    else:
        email = email.strip().lower()
        validate_email(email)
    EditionGate.objects.select_for_update().get(pk=1)
    testimony = (
        Testimony.objects.select_for_update().filter(public_id=public_id).first()
    )
    if (
        testimony is None
        or public_status(public_id, using=settings.PUBLIC_READ_DATABASE) != "public"
    ):
        raise ReportRefused("testimony unavailable")
    consume_report_limit("report-ip", remote_ip, now)
    if email is None:
        _accept(
            testimony,
            email=None,
            locale=locale,
            reason=reason,
            grounds=grounds,
            received_at=now,
            confirmed_at=None,
        )
        return None
    token = token_urlsafe(32)
    PendingReport.objects.create(
        testimony=testimony,
        email=email,
        locale=locale,
        reason=reason,
        grounds=grounds,
        token_hash=sha256(token.encode()).hexdigest(),
        received_at=now,
        expires_at=now + timedelta(hours=24),
    )
    return token


@transaction.atomic
def confirm_report(token: str, now: datetime) -> Notice:
    """Consume one live email proof, creating its notice, case and effects once.

    Confirmation serializes on the target testimony and proof row. Reporter
    limits are counted only with successful confirmation; concurrent repeats
    cannot create duplicate notices or exceed the reporter's daily cap.
    """
    digest = sha256(token.encode()).hexdigest()
    testimony_id = (
        PendingReport.objects.filter(token_hash=digest)
        .values_list("testimony_id", flat=True)
        .first()
    )
    if testimony_id is None or timezone.is_naive(now):
        raise ReportRefused("invalid or expired report confirmation")
    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    pending = (
        PendingReport.objects.select_for_update()
        .filter(token_hash=digest, testimony=testimony)
        .first()
    )
    if pending is None or pending.expires_at <= now or pending.received_at > now:
        raise ReportRefused("invalid or expired report confirmation")
    consume_report_limit("report-email", pending.email, now)
    notice = _accept(
        testimony,
        email=pending.email,
        locale=pending.locale,
        reason=pending.reason,
        grounds=pending.grounds,
        received_at=pending.received_at,
        confirmed_at=now,
    )
    pending.delete()
    return notice


def expire_pending_reports(now: datetime) -> int:
    """Erase unconfirmed report content and bearer digests once their window ends."""
    if timezone.is_naive(now):
        raise ValueError("timezone-aware instant required")
    deleted, _ = PendingReport.objects.filter(expires_at__lte=now).delete()
    return deleted
