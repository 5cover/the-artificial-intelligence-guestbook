from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from time import monotonic, sleep
from typing import Any

import pytest
from django.db import close_old_connections, connection, transaction
from django.utils import timezone

from archive_service.capture import capture_edition
from core.models import Account, ConsentRecord, Revision, Testimony
from privacy_service.models import EditionGate, EditionRelease, WithdrawalRequest

SCHEMAS = Path(__file__).resolve().parents[3] / "archive" / "schema"
pytestmark = pytest.mark.django_db(transaction=True)


def published() -> Testimony:
    EditionGate.objects.get_or_create(pk=1)
    when = datetime(2026, 1, 1, tzinfo=UTC)
    account = Account.objects.create(email="person@example.org")
    testimony = Testimony.objects.create(
        account=account,
        received_at=when,
        published_at=when,
        public_id="1",
        state="published",
        licence="CC-BY-4.0",
    )
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="public body",
        identity_mode="anonymous",
        language="en",
        submitted_at=when,
        reviewed_at=when,
        revision_number=1,
        live_at=when,
    )
    ConsentRecord.objects.create(
        testimony=testimony,
        revision=revision,
        declared_age_band="16-or-over",
        publication_consent_at=when,
        licence_grant_version="1",
        terms_version="1",
        privacy_notice_version="1",
        consent_locale="en",
    )
    testimony.archived_revision = revision
    testimony.save(update_fields=["archived_revision"])
    return testimony


def test_capture_freezes_eligible_membership(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "archive_service.capture.timezone.now", lambda: datetime(2028, 1, 1, tzinfo=UTC)
    )
    published()
    release_id = capture_edition("2026.0", SCHEMAS)
    release = EditionRelease.objects.get(pk=release_id)
    assert release.state == "candidate"
    assert release.membership.count() == 1
    assert release.frozen_snapshot is not None
    assert release.frozen_snapshot["testimonies"][0]["body"] == "public body"


def test_waiting_capture_sees_protection_that_committed_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "archive_service.capture.timezone.now", lambda: datetime(2028, 1, 1, tzinfo=UTC)
    )
    testimony = published()
    started = Event()
    worker_pid: list[int] = []

    def capture() -> int:
        close_old_connections()
        try:
            with connection.cursor() as cursor:
                cursor.execute("select pg_backend_pid()")
                row = cursor.fetchone()
                assert row is not None
                worker_pid.append(row[0])
            started.set()
            return capture_edition("2026.0", SCHEMAS)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with transaction.atomic():
            EditionGate.objects.select_for_update().get(pk=1)
            future = pool.submit(capture)
            assert started.wait(timeout=5)
            deadline = monotonic() + 5
            while True:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "select wait_event_type from pg_stat_activity where pid = %s",
                        [worker_pid[0]],
                    )
                    status = cursor.fetchone()
                if status is not None and status[0] == "Lock":
                    break
                if monotonic() >= deadline:
                    pytest.fail("capture did not wait for the edition gate")
                sleep(0.02)
            WithdrawalRequest.objects.create(
                testimony=testimony,
                scope="testimony",
                requested_at=timezone.now(),
                verified_at=timezone.now(),
                blocked=True,
            )
        release = EditionRelease.objects.get(pk=future.result(timeout=5))
    assert not release.membership.exists()
    assert release.frozen_snapshot is not None
    assert release.frozen_snapshot["testimonies"] == []


def test_projection_excludes_private_data_and_refuses_incomplete_identity() -> None:
    from archive_service.projection import ProjectionRefused, public_record

    testimony = published()
    record = public_record(testimony)
    assert "person@example.org" not in str(record)
    assert record["body"] == "public body"
    revision = testimony.archived_revision
    assert revision is not None
    revision.identity_mode = None
    revision.save(update_fields=["identity_mode"])
    testimony.refresh_from_db()
    with pytest.raises(ProjectionRefused, match="incomplete"):
        public_record(testimony)


def test_projection_refuses_underage_identity_restriction_violation() -> None:
    from archive_service.projection import ProjectionRefused, public_record

    testimony = published()
    revision = testimony.archived_revision
    assert revision is not None
    consent = revision.consent
    consent.declared_age_band = "under-16"
    consent.parental_consent_at = timezone.now()
    consent.parental_method = "email-link"
    consent.parent_withdrawal_token_hash = "withdrawal-token-digest"
    consent.save(
        update_fields=[
            "declared_age_band",
            "parental_consent_at",
            "parental_method",
            "parent_withdrawal_token_hash",
        ]
    )
    revision.link = "https://example.org/identity"
    revision.save(update_fields=["link"])
    testimony.refresh_from_db()
    with pytest.raises(ProjectionRefused):
        public_record(testimony)


def test_projection_refuses_absent_parental_authorization() -> None:
    from archive_service.projection import ProjectionRefused, public_record

    testimony = published()
    revision = testimony.archived_revision
    assert revision is not None
    consent = revision.consent
    consent.declared_age_band = "under-16"
    consent.save(update_fields=["declared_age_band"])
    testimony.refresh_from_db()
    with pytest.raises(ProjectionRefused):
        public_record(testimony)


def test_projection_accepts_standing_authorization_from_earlier_public_revision() -> (
    None
):
    from archive_service.projection import public_record

    testimony = published()
    first = testimony.archived_revision
    assert first is not None
    consent = first.consent
    consent.declared_age_band = "under-16"
    consent.parental_consent_at = timezone.now()
    consent.parental_method = "email-link"
    consent.parent_withdrawal_token_hash = "withdrawal-token-digest"
    consent.save(
        update_fields=[
            "declared_age_band",
            "parental_consent_at",
            "parental_method",
            "parent_withdrawal_token_hash",
        ]
    )
    second = Revision.objects.create(
        testimony=testimony,
        sequence=2,
        state="approved",
        body="new public body",
        language="en",
        identity_mode="anonymous",
        submitted_at=first.submitted_at,
        reviewed_at=first.reviewed_at,
        revision_number=2,
        live_at=first.live_at,
    )
    ConsentRecord.objects.create(
        testimony=testimony,
        revision=second,
        declared_age_band="under-16",
        publication_consent_at=timezone.now(),
        licence_grant_version="1",
        terms_version="1",
        privacy_notice_version="1",
        consent_locale="en",
    )
    testimony.archived_revision = second
    testimony.save(update_fields=["archived_revision"])
    assert public_record(testimony)["body"] == "new public body"


def test_public_routes_enforce_visibility_and_content_free_tombstones(
    client: Any, settings: Any
) -> None:
    settings.ROOT_URLCONF = "archive_service.urls"
    testimony = published()
    revision = testimony.archived_revision
    assert revision is not None
    revision.body = (
        "# Heading\n\n<script>alert(1)</script> ![cat](https://example.org/cat.png)"
    )
    revision.save(update_fields=["body"])
    neutral = client.get("/testimonies/1", HTTP_ACCEPT_LANGUAGE="fr")
    assert neutral.status_code == 302
    assert neutral["Location"] == "/fr/testimonies/1"
    assert "Accept-Language" in neutral["Vary"]
    page = client.get("/fr/testimonies/1")
    assert page.status_code == 200
    assert b"<h2>Heading</h2>" in page.content
    assert b"<script>" not in page.content
    assert b"<img" not in page.content
    assert b"person@example.org" not in page.content
    data = client.get("/data/testimonies/1.json")
    assert data.status_code == 200
    assert data["Access-Control-Allow-Origin"] == "*"
    assert "person@example.org" not in str(data.json())
    testimony.contributor_hiding = "manual"
    testimony.save(update_fields=["contributor_hiding"])
    assert client.get("/testimonies/1").status_code == 404
    assert client.get("/data/testimonies/1.json").status_code == 404
    assert client.get("/testimonies/01").status_code == 404
    testimony.state = "withdrawn"
    testimony.save(update_fields=["state"])
    withdrawn = client.get("/data/testimonies/1.json")
    assert withdrawn.status_code == 410
    assert withdrawn.json() == {"public_id": "1", "status": "withdrawn"}
    tombstone = client.get("/en/testimonies/1")
    assert tombstone.status_code == 410
    assert b"Heading" not in tombstone.content
    assert b"person@example.org" not in tombstone.content


def test_public_view_has_no_exact_timestamps_or_private_fields() -> None:
    published()
    with connection.cursor() as cursor:
        cursor.execute("select * from archive_public_testimony")
        names = {column.name for column in cursor.description}
        row = cursor.fetchone()
    assert row is not None
    assert {"published_on", "edition_period", "live_on"} <= names
    assert not names.intersection(
        {
            "email",
            "account_id",
            "testimony_id",
            "received_at",
            "published_at",
            "live_at",
            "declared_age_band",
            "parent_withdrawal_token_hash",
        }
    )


def test_public_index_and_withdrawals_are_content_free(
    client: Any, settings: Any
) -> None:
    settings.ROOT_URLCONF = "archive_service.urls"
    testimony = published()
    response = client.get("/data/testimonies.json")
    assert response.status_code == 200
    assert [row["public_id"] for row in response.json()["testimonies"]] == ["1"]
    assert "public body" not in str(response.json())
    assert "person@example.org" not in str(response.json())
    release = EditionRelease.objects.create(edition_id="2026.0", state="published")
    from privacy_service.models import EditionMembership

    EditionMembership.objects.create(
        release=release,
        testimony=testimony,
        revision=testimony.archived_revision,
        consent_path="self",
    )
    testimony.state = "withdrawn"
    testimony.save(update_fields=["state"])
    assert client.get("/data/testimonies.json").json()["testimonies"] == []
    withdrawals = client.get("/data/withdrawals.json").json()["withdrawals"]
    assert withdrawals == [{"public_id": "1", "editions": ["2026.0"]}]
