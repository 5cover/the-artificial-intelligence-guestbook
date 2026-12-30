from datetime import timedelta
from io import StringIO

import pytest
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from accounts.models import RateLimitEvent, SignInToken
from accounts.retention import expire_ephemeral_data

pytestmark = pytest.mark.django_db


def test_cleanup_preserves_live_proofs_and_in_window_rate_events() -> None:
    now = timezone.now()
    live = SignInToken.objects.create(
        token_hash="1" * 64,
        email="live@example.com",
        created_at=now - timedelta(minutes=1),
        expires_at=now + timedelta(minutes=14),
    )
    SignInToken.objects.create(
        token_hash="2" * 64,
        email="old@example.com",
        created_at=now - timedelta(minutes=20),
        expires_at=now - timedelta(minutes=5),
    )
    SignInToken.objects.create(
        token_hash="3" * 64,
        email="used@example.com",
        created_at=now - timedelta(minutes=2),
        expires_at=now + timedelta(minutes=13),
        used_at=now - timedelta(minutes=1),
    )
    recent = RateLimitEvent.objects.create(
        scope="sign-in-email", key_digest="a" * 64, at=now - timedelta(minutes=20)
    )
    RateLimitEvent.objects.create(
        scope="sign-in-email", key_digest="b" * 64, at=now - timedelta(hours=2)
    )
    parent_recent = RateLimitEvent.objects.create(
        scope="parental-email", key_digest="c" * 64, at=now - timedelta(hours=2)
    )
    RateLimitEvent.objects.create(
        scope="parental-email", key_digest="d" * 64, at=now - timedelta(days=2)
    )
    Session.objects.create(
        session_key="expired",
        session_data="data",
        expire_date=now - timedelta(seconds=1),
    )
    Session.objects.create(
        session_key="live", session_data="data", expire_date=now + timedelta(seconds=1)
    )
    result = expire_ephemeral_data(now)
    assert (result.sign_in_tokens, result.rate_limit_events, result.sessions) == (
        2,
        2,
        1,
    )
    assert list(SignInToken.objects.values_list("pk", flat=True)) == [live.pk]
    assert set(RateLimitEvent.objects.values_list("pk", flat=True)) == {
        recent.pk,
        parent_recent.pk,
    }
    assert list(Session.objects.values_list("session_key", flat=True)) == ["live"]


def test_daily_command_alerts_about_unimplemented_retention() -> None:
    output = StringIO()
    with pytest.raises(CommandError, match="Daily retention remains incomplete"):
        call_command("run_daily_retention", stdout=output)
    assert "sign-in tokens deleted:" in output.getvalue()
    assert "rate-limit events deleted:" in output.getvalue()
