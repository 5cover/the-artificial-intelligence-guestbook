from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.core.exceptions import ValidationError
from django.db import close_old_connections
from django.utils import timezone

from accounts.authentication import issue_sign_in, redeem_sign_in
from accounts.models import SignInToken
from core.models import Account


@pytest.mark.django_db(transaction=True)
def test_only_successful_redemption_creates_account_and_consumes_proof() -> None:
    now = timezone.now()
    token = issue_sign_in("Person@example.org", now)
    assert not Account.objects.exists()
    assert not SignInToken.objects.filter(token_hash=token).exists()
    account = redeem_sign_in(token, "fr", now + timedelta(seconds=1))
    assert account is not None
    assert account.email == "person@example.org"
    assert account.locale == "fr"
    assert redeem_sign_in(token, "en", now + timedelta(seconds=2)) is None
    assert Account.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_expired_proof_does_not_create_account() -> None:
    now = timezone.now()
    token = issue_sign_in("person@example.org", now)
    assert redeem_sign_in(token, "en", now + timedelta(minutes=15)) is None
    assert not Account.objects.exists()


@pytest.mark.django_db
def test_invalid_address_does_not_create_a_token() -> None:
    with pytest.raises(ValidationError):
        issue_sign_in("not an email", timezone.now())
    assert not SignInToken.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_concurrent_redemptions_consume_one_proof_once() -> None:
    now = timezone.now()
    token = issue_sign_in("person@example.org", now)
    start = Barrier(2)

    def redeem() -> bool:
        close_old_connections()
        try:
            start.wait(timeout=5)
            return redeem_sign_in(token, "en", now + timedelta(seconds=1)) is not None
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: redeem(), range(2)))
    assert sorted(outcomes) == [False, True]
    assert Account.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_redemption_does_not_move_last_sign_in_backwards() -> None:
    now = timezone.now()
    first = issue_sign_in("person@example.org", now)
    second = issue_sign_in("person@example.org", now)
    later = now + timedelta(seconds=2)
    assert redeem_sign_in(first, "en", later) is not None
    account = redeem_sign_in(second, "fr", now + timedelta(seconds=1))
    assert account is not None
    assert account.last_sign_in_at == later
    assert account.locale == "en"
