"""Single-use contributor authentication without exposing account existence."""

from datetime import datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe

from django.core.validators import validate_email
from django.db import connection, transaction
from django.db.models import Q

from accounts.models import SignInToken
from accounts.rate_limits import consume_sign_in_limits
from core.models import Account


def lock_email(email: str) -> None:
    """Serialize sign-in and closure for one normalized address until commit.

    The caller must already be in a transaction. The database lock is released
    at transaction end; no email is written into a lock table.
    Hash collisions only serialize unrelated accounts; they do not grant access.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("email lock requires a transaction")
    digest = sha256(email.strip().lower().encode()).digest()
    lock_key = int.from_bytes(digest[:8], byteorder="big", signed=True)
    with connection.cursor() as cursor:
        cursor.execute("select pg_advisory_xact_lock(%s)", [lock_key])


def issue_sign_in(email: str, now: datetime) -> str:
    """Store a digest, not a credential or account, and return the bearer token.

    The operation validates the address; the caller must enforce rate limits.
    Delivery is a separate effect; issuing a token does not reveal account existence.
    """
    address = email.strip().lower()
    validate_email(address)
    token = token_urlsafe(32)
    with transaction.atomic():
        lock_email(address)
        SignInToken.objects.create(
            token_hash=sha256(token.encode()).hexdigest(),
            email=address,
            created_at=now,
            expires_at=now + timedelta(minutes=15),
        )
    return token


def request_sign_in(email: str, remote_ip: str, now: datetime) -> str:
    """Apply both abuse limits and issue one token, or commit neither change."""
    address = email.strip().lower()
    validate_email(address)
    with transaction.atomic():
        consume_sign_in_limits(address, remote_ip, now)
        return issue_sign_in(address, now)


def redeem_sign_in(token: str, locale: str, now: datetime) -> Account | None:
    """Consume a live token and create or find its account in one transaction.

    Row locking prevents two redemptions of the same proof from both succeeding.
    A rollback leaves both token use and account creation unapplied.
    """
    if locale not in {"en", "fr"}:
        raise ValueError("unsupported interface locale")
    digest = sha256(token.encode()).hexdigest()
    with transaction.atomic():
        address = (
            SignInToken.objects.filter(token_hash=digest)
            .values_list("email", flat=True)
            .first()
        )
        if address is None:
            return None
        lock_email(address)
        proof = (
            SignInToken.objects.select_for_update()
            .filter(
                token_hash=digest,
                used_at__isnull=True,
                expires_at__gt=now,
                created_at__lte=now,
            )
            .first()
        )
        if proof is None:
            return None
        account, _ = Account.objects.get_or_create(
            email=proof.email, defaults={"locale": locale}
        )
        Account.objects.filter(pk=account.pk).filter(
            Q(last_sign_in_at__isnull=True) | Q(last_sign_in_at__lt=now)
        ).update(last_sign_in_at=now)
        account.refresh_from_db(fields=["last_sign_in_at"])
        proof.used_at = now
        proof.save(update_fields=["used_at"])
        return account
