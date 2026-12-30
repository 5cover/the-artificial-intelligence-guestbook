"""Private moderator authentication, independent of contributor sessions."""

from datetime import timedelta
from hashlib import sha256

import pyotp
from django.contrib.sessions.backends.base import SessionBase
from django.db import transaction
from django.utils import timezone

from backoffice.models import ModeratorCredential, RecoveryCode

_SESSION_KEY = "private_moderator"
_LOCK_AFTER = 5
_LOCK_DURATION = timedelta(minutes=5)


def _digest(code: str) -> str:
    return sha256(code.encode("utf-8")).hexdigest()


@transaction.atomic
def verify_moderator(name: str, code: str) -> tuple[int, int] | None:
    """Consume one OTP or recovery code under a row lock before issuing a session.

    The TOTP time step and recovery code cannot be accepted twice, including by
    concurrent requests. Failed attempts persist and temporarily lock the named
    account; callers must not hold an outer transaction that rolls those writes
    back. Returns the credential ID and session version only on success.
    """
    if not name or len(name) > 100 or not code or len(code) > 128:
        return None
    moderator = (
        ModeratorCredential.objects.select_for_update().filter(name=name).first()
    )
    if moderator is None or not moderator.active:
        return None
    now = timezone.now()
    if moderator.locked_until is not None and moderator.locked_until > now:
        return None
    accepted = False
    try:
        timecode = pyotp.TOTP(moderator.totp_secret).verify_and_get_timecode(
            code, for_time=now, valid_window=1
        )
    except pyotp.OTPVerificationError:
        recovery = RecoveryCode.objects.filter(
            moderator=moderator, digest=_digest(code)
        ).first()
        if recovery is not None:
            recovery.delete()
            accepted = True
    else:
        if timecode > moderator.last_timecode:
            moderator.last_timecode = timecode
            accepted = True
    if accepted:
        moderator.failed_attempts = 0
        moderator.locked_until = None
    else:
        moderator.failed_attempts += 1
        if moderator.failed_attempts >= _LOCK_AFTER:
            moderator.failed_attempts = 0
            moderator.locked_until = now + _LOCK_DURATION
    moderator.save(update_fields=["last_timecode", "failed_attempts", "locked_until"])
    return (moderator.pk, moderator.session_version) if accepted else None


def sign_in(session: SessionBase, name: str, code: str) -> bool:
    """Start a private session only after credential consumption has committed."""
    identity = verify_moderator(name, code)
    if identity is None:
        return False
    session.flush()
    session[_SESSION_KEY] = list(identity)
    session.set_expiry(8 * 60 * 60)
    return True


def moderator_for_session(session: SessionBase) -> ModeratorCredential | None:
    """Resolve active authority afresh on every private request."""
    value = session.get(_SESSION_KEY)
    if (
        not isinstance(value, list)
        or len(value) != 2
        or type(value[0]) is not int
        or type(value[1]) is not int
    ):
        return None
    return ModeratorCredential.objects.filter(
        pk=value[0], session_version=value[1], active=True
    ).first()
