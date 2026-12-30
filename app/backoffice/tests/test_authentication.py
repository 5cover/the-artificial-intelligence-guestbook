import secrets
from datetime import timedelta

import pyotp
import pytest
from django.contrib.sessions.backends.db import SessionStore
from django.utils import timezone

from backoffice.authentication import (
    _digest,
    moderator_for_session,
    sign_in,
    verify_moderator,
)
from backoffice.models import ModeratorCredential, RecoveryCode

pytestmark = pytest.mark.django_db(transaction=True)


def credential() -> ModeratorCredential:
    return ModeratorCredential.objects.create(
        name="custodian", totp_secret=pyotp.random_base32()
    )


def test_otp_is_single_use_and_session_is_revocable() -> None:
    moderator = credential()
    session = SessionStore()
    code = pyotp.TOTP(moderator.totp_secret).now()
    assert sign_in(session, moderator.name, code)
    assert moderator_for_session(session) == moderator
    assert verify_moderator(moderator.name, code) is None
    moderator.session_version += 1
    moderator.save(update_fields=["session_version"])
    assert moderator_for_session(session) is None


def test_recovery_code_is_consumed_once() -> None:
    moderator = credential()
    code = secrets.token_hex(16)
    RecoveryCode.objects.create(moderator=moderator, digest=_digest(code))
    assert verify_moderator(moderator.name, code) is not None
    assert verify_moderator(moderator.name, code) is None
    assert not RecoveryCode.objects.exists()


def test_failed_attempts_lock_account_then_expire() -> None:
    moderator = credential()
    for _ in range(5):
        assert verify_moderator(moderator.name, "wrong") is None
    moderator.refresh_from_db()
    assert moderator.locked_until is not None
    code = pyotp.TOTP(moderator.totp_secret).now()
    assert verify_moderator(moderator.name, code) is None
    moderator.locked_until = timezone.now() - timedelta(seconds=1)
    moderator.save(update_fields=["locked_until"])
    assert verify_moderator(moderator.name, code) is not None


def test_inactive_or_malformed_session_has_no_authority() -> None:
    moderator = credential()
    session = SessionStore()
    session["private_moderator"] = [moderator.pk, moderator.session_version]
    moderator.active = False
    moderator.save(update_fields=["active"])
    assert moderator_for_session(session) is None
    session["private_moderator"] = [True, 1]
    assert moderator_for_session(session) is None


def test_concurrent_use_of_one_otp_accepts_only_one_request() -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import connections

    moderator = credential()
    name = moderator.name
    code = pyotp.TOTP(moderator.totp_secret).now()
    barrier = Barrier(2)

    def attempt() -> tuple[int, int] | None:
        try:
            barrier.wait(timeout=5)
            return verify_moderator(name, code)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(attempt) for _ in range(2)]
        results = [future.result(timeout=10) for future in futures]
    assert sum(result is not None for result in results) == 1
