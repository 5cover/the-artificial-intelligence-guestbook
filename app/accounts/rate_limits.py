"""Short-lived keyed rate limits for authentication and other public actions."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256
from hmac import digest as hmac_digest
from ipaddress import ip_address

from django.conf import settings
from django.db import connection
from django.db.models import Q

from accounts.models import RateLimitEvent


class RateLimitExceeded(Exception):
    """The operation would exceed an applicable rate limit."""


def _key(scope: str, value: str, now: datetime) -> str:
    day = now.astimezone(UTC).date().isoformat()
    message = f"{day}\0{scope}\0{value}".encode()
    return hmac_digest(settings.SECRET_KEY.encode(), message, sha256).hex()


def consume_sign_in_limits(email: str, remote_ip: str, now: datetime) -> None:
    """Atomically count one sign-in request without storing an address or raw IP.

    At most five requests per address and three per network address are accepted
    within the previous hour. The keyed value changes daily; the previous day's key
    is also checked when the window crosses midnight. Caller wraps this and token issuance in the
    same transaction. Failure creates no events; competing requests serialize.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("sign-in rate limits require a transaction")
    network = str(ip_address(remote_ip))
    keys = [
        ("sign-in-email", _key("sign-in-email", email.strip().lower(), now), 5),
        ("sign-in-ip", _key("sign-in-ip", network, now), 3),
    ]
    previous = now - timedelta(hours=1)
    prior_keys: dict[str, str] = {}
    if now.astimezone(UTC).date() != previous.astimezone(UTC).date():
        prior_keys = {
            "sign-in-email": _key("sign-in-email", email.strip().lower(), previous),
            "sign-in-ip": _key("sign-in-ip", network, previous),
        }
    lock_keys = sorted(
        {
            int.from_bytes(bytes.fromhex(key)[:8], "big", signed=True)
            for key in [*(item[1] for item in keys), *prior_keys.values()]
        }
    )
    for lock_key in lock_keys:
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(%s)", [lock_key])
    for scope, key, limit in keys:
        candidate_keys = [key]
        if scope in prior_keys:
            candidate_keys.append(prior_keys[scope])
        count = RateLimitEvent.objects.filter(
            scope=scope, key_digest__in=candidate_keys, at__gt=previous, at__lte=now
        ).count()
        if count >= limit:
            raise RateLimitExceeded
    RateLimitEvent.objects.bulk_create(
        [RateLimitEvent(scope=scope, key_digest=key, at=now) for scope, key, _ in keys]
    )


def consume_parental_limit(email: str, now: datetime) -> None:
    """Count a request to one parent, at most three in a rolling 24 hours.

    The caller must create or replace the parental request in the same transaction.
    Its rollback also rolls back this count. Both daily keys are locked in order so
    requests across midnight cannot each observe the same remaining capacity.
    No parent address is retained in the rate-limit events.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("parental rate limit requires a transaction")
    address = email.strip().lower()
    start = now - timedelta(days=1)
    keys = {
        _key("parental-email", address, now),
        _key("parental-email", address, start),
    }
    for lock_key in sorted(
        int.from_bytes(bytes.fromhex(key)[:8], "big", signed=True) for key in keys
    ):
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(%s)", [lock_key])
    if (
        RateLimitEvent.objects.filter(
            scope="parental-email", key_digest__in=keys, at__gt=start, at__lte=now
        ).count()
        >= 3
    ):
        raise RateLimitExceeded
    RateLimitEvent.objects.create(
        scope="parental-email", key_digest=_key("parental-email", address, now), at=now
    )


def consume_search_limit(remote_ip: str, now: datetime) -> None:
    """Allow at most 60 searches per network address in any rolling minute.

    The caller wraps this in a transaction. The keyed value, not the address or
    search query, is retained. Lock both daily keys across midnight so rotation
    cannot reset the window while concurrent requests are being counted.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("search rate limit requires a transaction")
    address = str(ip_address(remote_ip))
    start = now - timedelta(minutes=1)
    keys = {_key("search-ip", address, now), _key("search-ip", address, start)}
    for lock_key in sorted(
        int.from_bytes(bytes.fromhex(key)[:8], "big", signed=True) for key in keys
    ):
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(%s)", [lock_key])
    count = RateLimitEvent.objects.filter(
        scope="search-ip", key_digest__in=keys, at__gt=start, at__lte=now
    ).count()
    if count >= 60:
        raise RateLimitExceeded
    RateLimitEvent.objects.create(
        scope="search-ip", key_digest=_key("search-ip", address, now), at=now
    )


def expire_rate_limits(now: datetime) -> int:
    """Delete events only after the counting window for their scope expires."""
    deleted, _ = RateLimitEvent.objects.filter(
        Q(
            scope__in=["parental-email", "report-email", "report-ip"],
            at__lte=now - timedelta(days=1),
        )
        | Q(scope="search-ip", at__lte=now - timedelta(minutes=1))
        | (
            ~Q(scope__in=["parental-email", "report-email", "report-ip", "search-ip"])
            & Q(at__lte=now - timedelta(hours=1))
        )
    ).delete()
    return deleted


def consume_report_limit(scope: str, value: str, now: datetime) -> None:
    """Count a report submission IP or confirmed reporter over a rolling day.

    Call under the same transaction as the pending report or confirmed notice.
    Raw IP addresses and reporter addresses never enter rate-limit records.
    The email limit counts confirmations, not unconfirmed form submissions.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("report rate limits require a transaction")
    if scope == "report-ip":
        value = str(ip_address(value))
        limit = 10
    elif scope == "report-email":
        value = value.strip().lower()
        limit = 3
    else:
        raise ValueError("unsupported report rate-limit scope")
    start = now - timedelta(days=1)
    keys = {_key(scope, value, now), _key(scope, value, start)}
    for lock_key in sorted(
        int.from_bytes(bytes.fromhex(key)[:8], "big", signed=True) for key in keys
    ):
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(%s)", [lock_key])
    if (
        RateLimitEvent.objects.filter(
            scope=scope, key_digest__in=keys, at__gt=start, at__lte=now
        ).count()
        >= limit
    ):
        raise RateLimitExceeded
    RateLimitEvent.objects.create(
        scope=scope, key_digest=_key(scope, value, now), at=now
    )
