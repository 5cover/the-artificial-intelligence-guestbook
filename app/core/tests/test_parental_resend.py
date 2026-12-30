from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from hashlib import sha256
from threading import Barrier

import pytest
from django.db import close_old_connections
from django.utils import timezone

from accounts.models import RateLimitEvent
from accounts.rate_limits import RateLimitExceeded, expire_rate_limits
from core.models import Account, ParentalRequest
from core.operations import (
    OperationRefused,
    Submission,
    resend_parental_request,
    submit_testimony,
)

pytestmark = pytest.mark.django_db(transaction=True)


def test_resend_rotates_exact_proof_and_preserves_it_when_limited() -> None:
    account = Account.objects.create(email="child@example.org")
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="Hello",
            language="en",
            age_band="under-16",
            locale="en",
            licence_version="1",
            terms_version="1",
            privacy_version="1",
            parent_email="Parent@example.org",
            parent_token_hash=sha256(b"original").hexdigest(),
        ),
    )
    revision = testimony.revisions.get()
    now = timezone.now()
    address, first = resend_parental_request(account.pk, revision.pk, now)
    assert address == "parent@example.org"
    assert (
        ParentalRequest.objects.get(revision=revision).token_hash
        == sha256(first.encode()).hexdigest()
    )
    _, second = resend_parental_request(
        account.pk, revision.pk, now + timedelta(seconds=1)
    )
    with pytest.raises(RateLimitExceeded):
        resend_parental_request(account.pk, revision.pk, now + timedelta(seconds=2))
    assert (
        ParentalRequest.objects.get(revision=revision).token_hash
        == sha256(second.encode()).hexdigest()
    )
    assert RateLimitEvent.objects.filter(scope="parental-email").count() == 3
    assert expire_rate_limits(now + timedelta(hours=2)) == 0
    assert expire_rate_limits(now + timedelta(days=1, seconds=2)) == 3


def test_expired_request_cannot_be_renewed() -> None:
    account = Account.objects.create(email="child@example.org")
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="Hello",
            language="en",
            age_band="under-16",
            locale="en",
            licence_version="1",
            terms_version="1",
            privacy_version="1",
            parent_email="parent@example.org",
            parent_token_hash=sha256(b"original").hexdigest(),
        ),
    )
    revision = testimony.revisions.get()
    request = ParentalRequest.objects.get(revision=revision)
    with pytest.raises(OperationRefused):
        resend_parental_request(account.pk, revision.pk, request.expires_at)


def test_parallel_resends_do_not_exceed_parent_limit() -> None:
    account = Account.objects.create(email="child@example.org")
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="Hello",
            language="en",
            age_band="under-16",
            locale="en",
            licence_version="1",
            terms_version="1",
            privacy_version="1",
            parent_email="parent@example.org",
            parent_token_hash=sha256(b"original").hexdigest(),
        ),
    )
    revision = testimony.revisions.get()
    now = timezone.now()
    resend_parental_request(account.pk, revision.pk, now)
    start = Barrier(2)

    def resend() -> bool:
        close_old_connections()
        try:
            start.wait(timeout=5)
            try:
                resend_parental_request(
                    account.pk, revision.pk, now + timedelta(seconds=1)
                )
                return True
            except RateLimitExceeded:
                return False
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: resend(), range(2)))
    assert sorted(results) == [False, True]
    assert RateLimitEvent.objects.filter(scope="parental-email").count() == 3
