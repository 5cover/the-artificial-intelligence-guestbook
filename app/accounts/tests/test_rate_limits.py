from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier

import pytest
from django.db import close_old_connections

from accounts.authentication import request_sign_in
from accounts.models import RateLimitEvent, SignInToken
from accounts.rate_limits import RateLimitExceeded, expire_rate_limits

pytestmark = pytest.mark.django_db(transaction=True)


def test_limit_rolls_back_both_counters_and_token() -> None:
    now = datetime(2026, 12, 1, 12, tzinfo=UTC)
    for _ in range(3):
        request_sign_in("person@example.org", "192.0.2.1", now)
    with pytest.raises(RateLimitExceeded):
        request_sign_in("person@example.org", "192.0.2.1", now)
    assert SignInToken.objects.count() == 3
    assert RateLimitEvent.objects.count() == 6
    assert not RateLimitEvent.objects.filter(key_digest__contains="192.0.2.1").exists()
    assert expire_rate_limits(now + timedelta(hours=1)) == 6


def test_simultaneous_requests_cannot_exceed_limit() -> None:
    now = datetime(2026, 12, 1, 12, tzinfo=UTC)
    for _ in range(2):
        request_sign_in("person@example.org", "192.0.2.1", now)
    start = Barrier(2)

    def issue() -> bool:
        close_old_connections()
        try:
            start.wait(timeout=5)
            try:
                request_sign_in("person@example.org", "192.0.2.1", now)
                return True
            except RateLimitExceeded:
                return False
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: issue(), range(2)))
    assert sorted(results) == [False, True]
    assert SignInToken.objects.count() == 3
    assert RateLimitEvent.objects.count() == 6


def test_daily_key_rotation_does_not_reset_the_hourly_limit() -> None:
    before_midnight = datetime(2026, 12, 1, 23, 59, tzinfo=UTC)
    for _ in range(3):
        request_sign_in("person@example.org", "192.0.2.1", before_midnight)
    with pytest.raises(RateLimitExceeded):
        request_sign_in(
            "person@example.org", "192.0.2.1", before_midnight + timedelta(minutes=2)
        )


def test_search_limit_serializes_across_midnight_and_expires() -> None:
    from django.db import transaction

    from accounts.rate_limits import consume_search_limit

    now = datetime(2026, 12, 1, 23, 59, 45, tzinfo=UTC)
    for _ in range(59):
        with transaction.atomic():
            consume_search_limit("192.0.2.9", now)
    start = Barrier(2)

    def search() -> bool:
        close_old_connections()
        try:
            start.wait(timeout=5)
            with transaction.atomic():
                try:
                    consume_search_limit("192.0.2.9", now + timedelta(seconds=20))
                    return True
                except RateLimitExceeded:
                    return False
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: search(), range(2)))
    assert sorted(results) == [False, True]
    assert RateLimitEvent.objects.filter(scope="search-ip").count() == 60
    assert expire_rate_limits(now + timedelta(seconds=80)) == 60
