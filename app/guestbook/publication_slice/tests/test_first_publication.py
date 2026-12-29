from __future__ import annotations

import json
import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import timedelta
from pathlib import Path
from secrets import token_urlsafe
from threading import Barrier
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

import pytest
from django.conf import settings
from django.db import (
    IntegrityError,
    ProgrammingError,
    close_old_connections,
    connection,
    connections,
)
from django.db.backends.postgresql.base import DatabaseWrapper
from django.test import Client
from django.urls import path
from django.utils.timezone import now
from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
from psycopg import sql
from pytest_django.fixtures import Settings

from guestbook.publication_slice import operations, public, store, views

if TYPE_CHECKING:
    from django.test.client import _MonkeyPatchedWSGIResponse

PROOF_READER = os.environ.get("GUESTBOOK_PROOF_READER")
pytestmark = pytest.mark.skipif(
    not PROOF_READER, reason="requires the isolated PostgreSQL proof reader role"
)
SOURCE = "# First testimony\n\nArtificial intelligence changed my work."


@dataclass(frozen=True)
class Submitted:
    testimony_id: int
    case: UUID
    revision: UUID
    token: str

    @property
    def approval_url(self) -> str:
        return f"/proof-office/{self.case}/approve"

    @property
    def parent_url(self) -> str:
        return f"/proof-parent/{self.token}"


@pytest.fixture
def submitted(proof: Proof) -> Submitted:
    case, revision = uuid4(), uuid4()
    token = token_urlsafe(32)
    at = now()
    with connection.cursor() as cursor:
        cursor.execute(
            """
            insert into publication_slice_testimony
                (case_locator, contributor_email, contributor_locale, received_at)
            values (%s, 'child@example.invalid', 'en', %s) returning id
            """,
            [case, at],
        )
        testimony = cursor.fetchone()[0]
        cursor.execute(
            """
            insert into publication_slice_revision (locator, testimony_id, sequence, body, language)
            values (%s, %s, 1, %s, 'en')
            """,
            [revision, testimony, SOURCE],
        )
        cursor.execute(
            """
            insert into publication_slice_consent
                (revision, publication_consent_at, licence_grant_version, terms_version,
                 privacy_notice_version, consent_locale, declared_age_band, consent_path)
            values (%s, %s, 'grant-v1', 'synthetic-terms-v1', 'privacy-v1', 'en', 'under-16', 'parental')
            """,
            [revision, at],
        )
        cursor.execute(
            """
            insert into publication_slice_parent_request (revision, email, token_digest, sent_at, expires_at)
            values (%s, 'parent@example.invalid', %s, %s, %s)
            """,
            [revision, operations.token_digest(token), at, at + timedelta(days=30)],
        )
    return Submitted(testimony, case, revision, token)


@dataclass
class Proof:
    reader: DatabaseWrapper
    journal: Path
    journal_available: bool = True

    def reserve(self, reservation: operations.Reservation) -> None:
        if not self.journal_available:
            raise operations.JournalUnavailable()
        path = self.journal / f"{reservation.public_id}.json"
        with path.open("x", encoding="utf-8") as file:
            json.dump(asdict(reservation), file, default=str)
            file.flush()
            os.fsync(file.fileno())

    def service(self) -> operations.Publication:
        return operations.Publication(
            store.PublicationStore(connections["default"]), self.reserve
        )

    def read(self, public_id: str) -> public.PublicTestimony | None:
        return public.find_public_testimony(self.reader, public_id)


@pytest.fixture
def proof(
    transactional_db: None, settings: Settings, tmp_path: Path
) -> Iterator[Proof]:
    assert PROOF_READER is not None
    package = Path(operations.__file__).parent
    with connection.cursor() as cursor:
        cursor.execute((package / "schema.sql").read_text(encoding="utf-8"))
        cursor.execute(
            sql.SQL("grant select on publication_slice_public to {}").format(
                sql.Identifier(PROOF_READER)
            )
        )
    reader = DatabaseWrapper(
        {**connection.settings_dict, "USER": PROOF_READER, "PASSWORD": ""},
        alias="publication_proof_reader",
    )
    harness = Proof(reader, tmp_path)
    api = views.PublicationViews(harness.service, harness.read)
    settings.ROOT_URLCONF = type(
        "PublicationProofURLConf",
        (),
        {
            "urlpatterns": [
                path("proof-office/<uuid:case>/approve", api.approve),
                path("proof-parent/<str:token>", api.parent),
                path("testimonies/<str:public_id>", api.permalink),
                path("data/testimonies/<str:public_id>.json", api.data),
                path("<str:locale>/testimonies/<str:public_id>", api.permalink),
            ]
        },
    )
    settings.TEMPLATES = [{**settings.TEMPLATES[0], "DIRS": [package / "templates"]}]
    settings.LANGUAGES = [("en", "English"), ("fr", "French")]
    yield harness
    reader.close()
    with connection.cursor() as cursor:
        cursor.execute(
            """
            drop view publication_slice_public;
            drop table publication_slice_testimony, publication_slice_revision,
                publication_slice_moderation, publication_slice_consent,
                publication_slice_parent_request, publication_slice_message_intent;
            drop sequence publication_slice_public_id_seq;
            """
        )


@pytest.fixture
def moderator() -> Client:
    client = Client()
    session = client.session
    session["publication_proof_moderator"] = "synthetic-moderator"
    session.save()
    return client


def approve(
    client: Client, submitted: Submitted, candidate: UUID | None = None
) -> _MonkeyPatchedWSGIResponse:
    return client.post(
        submitted.approval_url,
        {"candidate": str(candidate if candidate else submitted.revision)},
    )


def public_id_for(submitted: Submitted) -> str | None:
    with connection.cursor() as cursor:
        cursor.execute(
            "select public_id from publication_slice_testimony where id = %s",
            [submitted.testimony_id],
        )
        public_id = cursor.fetchone()[0]
        assert public_id is None or isinstance(public_id, str)
        return public_id


@pytest.mark.parametrize("parent_first", [False, True])
def test_exact_candidate_visible_only_after_both_post_decisions(
    submitted: Submitted, moderator: Client, proof: Proof, parent_first: bool
) -> None:
    parent = Client(enforce_csrf_checks=True)
    preview = parent.get(submitted.parent_url)
    assert preview.status_code == 200 and b"First testimony" in preview.content
    assert preview["Referrer-Policy"] == "no-referrer"
    assert "no-store" in preview["Cache-Control"]
    assert parent.post(submitted.parent_url).status_code == 403
    csrf = preview.cookies[settings.CSRF_COOKIE_NAME].value
    assert (
        parent.post(
            submitted.approval_url,
            {"candidate": str(submitted.revision)},
            HTTP_X_CSRFTOKEN=csrf,
        ).status_code
        == 403
    )
    assert parent.get("/testimonies/1").status_code == 404

    if parent_first:
        receipt = parent.post(submitted.parent_url, HTTP_X_CSRFTOKEN=csrf)
        assert receipt.status_code == 200 and b"not public yet" in receipt.content
    else:
        approval = approve(moderator, submitted)
        assert approval.json() == {"result": "awaiting-parent"}
    assert public_id_for(submitted) is None
    assert parent.get("/data/testimonies/1.json").status_code == 404
    assert list(proof.journal.glob("*.json")) == []

    if parent_first:
        approval = approve(moderator, submitted)
        assert approval.json() == {"result": "published", "public_id": "1"}
    else:
        receipt = parent.post(submitted.parent_url, HTTP_X_CSRFTOKEN=csrf)
        assert (
            receipt.status_code == 200
            and b"Read the published testimony" in receipt.content
        )

    assert parent.get(submitted.parent_url).status_code == 404
    assert parent.post(submitted.parent_url, HTTP_X_CSRFTOKEN=csrf).status_code == 404
    assert moderator.get(submitted.approval_url).status_code == 405
    assert approve(moderator, submitted).status_code == 409
    assert json.loads((proof.journal / "1.json").read_text(encoding="utf-8")) == {
        "testimony_id": submitted.testimony_id,
        "candidate": str(submitted.revision),
        "public_id": "1",
        "revision_number": 1,
    }
    redirect = parent.get("/testimonies/1", HTTP_ACCEPT_LANGUAGE="fr-CA, fr;q=0.9")
    assert redirect.status_code == 302 and redirect["Location"] == "/fr/testimonies/1"
    assert "Accept-Language" in redirect["Vary"]
    page = parent.get(redirect["Location"])
    assert page.status_code == 200 and b"<h2>First testimony</h2>" in page.content
    assert parent.get("/testimonies/01").status_code == 404
    response = parent.get("/data/testimonies/1.json")
    assert (
        response.status_code == 200 and response["Access-Control-Allow-Origin"] == "*"
    )
    record = response.json()
    schema = Path(settings.BASE_DIR).parent / "archive/schema/testimony.schema.json"
    Draft202012Validator(json.loads(schema.read_text(encoding="utf-8"))).validate(
        record
    )
    assert record["body"] == SOURCE and record["identity"] == {"mode": "anonymous"}
    assert record["url"] == "https://theaiguestbook.org/testimonies/1"
    assert "edition_id" not in record
    assert b"@example.invalid" not in response.content
    assert b"synthetic-terms-v1" not in response.content
    with connection.cursor() as cursor:
        cursor.execute("select count(*) from publication_slice_parent_request")
        assert cursor.fetchone() == (0,)
        cursor.execute(
            "select message, locale from publication_slice_message_intent order by message"
        )
        expected = [("first-publication", "en")]
        if not parent_first:
            expected.insert(0, ("approval-awaiting-parent", "en"))
        assert cursor.fetchall() == expected


def test_public_reader_role_cannot_select_private_tables(proof: Proof) -> None:
    with proof.reader.cursor() as cursor:
        cursor.execute("select current_user")
        assert cursor.fetchone() == (PROOF_READER,)
        for table in (
            "publication_slice_testimony",
            "publication_slice_revision",
            "publication_slice_consent",
            "publication_slice_moderation",
            "publication_slice_parent_request",
            "publication_slice_message_intent",
        ):
            with pytest.raises(ProgrammingError, match="permission denied"):
                cursor.execute(
                    sql.SQL("select * from {}").format(sql.Identifier(table))
                )
        cursor.execute("select * from publication_slice_public")
        assert cursor.fetchall() == []


def test_stale_review_and_parent_link_do_not_cross_candidate_boundary(
    submitted: Submitted, moderator: Client
) -> None:
    parent = Client()
    assert parent.get(submitted.parent_url).status_code == 200
    replacement = uuid4()
    with connection.cursor() as cursor:
        cursor.execute(
            """
            insert into publication_slice_revision (locator, testimony_id, sequence, body, language)
            values (%s, %s, 2, 'Replacement body', 'fr')
            """,
            [replacement, submitted.testimony_id],
        )
        cursor.execute(
            """
            insert into publication_slice_consent
                (revision, publication_consent_at, licence_grant_version, terms_version,
                 privacy_notice_version, consent_locale, declared_age_band, consent_path)
            select %s, %s, licence_grant_version, terms_version,
                privacy_notice_version, consent_locale, declared_age_band, consent_path
            from publication_slice_consent where revision = %s
            """,
            [replacement, now(), submitted.revision],
        )
        cursor.execute(
            "delete from publication_slice_parent_request where revision = %s",
            [submitted.revision],
        )
    assert approve(moderator, submitted).json() == {"result": "stale-candidate"}
    assert parent.post(submitted.parent_url).status_code == 404
    assert public_id_for(submitted) is None


def test_hold_blocks_parent_even_after_preview_and_approval(
    submitted: Submitted, moderator: Client
) -> None:
    parent = Client()
    assert approve(moderator, submitted).status_code == 200
    assert parent.get(submitted.parent_url).status_code == 200
    with connection.cursor() as cursor:
        cursor.execute(
            """
            insert into publication_slice_moderation (testimony_id, revision, actor, decision, decided_at)
            values (%s, %s, 'synthetic-moderator', 'quarantine', %s) returning id
            """,
            [submitted.testimony_id, submitted.revision, now()],
        )
        hold = cursor.fetchone()[0]
        cursor.execute(
            "update publication_slice_testimony set active_hold = %s where id = %s",
            [hold, submitted.testimony_id],
        )
    assert parent.get(submitted.parent_url).status_code == 404
    assert parent.post(submitted.parent_url).status_code == 404
    assert public_id_for(submitted) is None


def test_missing_journal_acknowledgment_leaves_parent_proof_usable(
    submitted: Submitted, moderator: Client, proof: Proof
) -> None:
    parent = Client()
    assert approve(moderator, submitted).json() == {"result": "awaiting-parent"}
    proof.journal_available = False
    assert parent.post(submitted.parent_url).status_code == 503
    assert public_id_for(submitted) is None
    assert parent.get(submitted.parent_url).status_code == 200
    assert parent.get("/data/testimonies/1.json").status_code == 404
    with connection.cursor() as cursor:
        cursor.execute("select parental_consent_at from publication_slice_consent")
        assert cursor.fetchone() == (None,)
    proof.journal_available = True
    assert parent.post(submitted.parent_url).status_code == 200
    assert public_id_for(submitted) == "2"


def test_database_rollback_does_not_undo_journal_reservation(
    submitted: Submitted,
    moderator: Client,
    proof: Proof,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert approve(moderator, submitted).json() == {"result": "awaiting-parent"}
    queue_message = store.PublicationStore.queue_contributor_message

    def reject_message(
        adapter: store.PublicationStore, candidate: store.Candidate, message: str
    ) -> None:
        queue_message(adapter, candidate, "invalid-message")

    with monkeypatch.context() as failing:
        failing.setattr(
            store.PublicationStore, "queue_contributor_message", reject_message
        )
        with pytest.raises(IntegrityError):
            proof.service().confirm_parental_authorization(submitted.token)
    assert (proof.journal / "1.json").is_file()
    assert public_id_for(submitted) is None and proof.read("1") is None
    assert Client().get(submitted.parent_url).status_code == 200
    assert (
        proof.service().confirm_parental_authorization(submitted.token).public_id == "2"
    )


@pytest.mark.parametrize("ineligible", ["expired", "same-address"])
def test_invalid_parental_proof_never_publishes(
    submitted: Submitted, moderator: Client, ineligible: str
) -> None:
    with connection.cursor() as cursor:
        if ineligible == "expired":
            cursor.execute(
                "update publication_slice_parent_request set sent_at = %s, expires_at = %s",
                [now() - timedelta(days=31), now() - timedelta(days=1)],
            )
        else:
            cursor.execute(
                "update publication_slice_parent_request set email = ' Child@Example.Invalid '"
            )
    assert approve(moderator, submitted).json() == {"result": "awaiting-parent"}
    assert Client().get(submitted.parent_url).status_code == 404
    assert Client().post(submitted.parent_url).status_code == 404
    assert public_id_for(submitted) is None


def test_racing_authorities_publish_once(submitted: Submitted, proof: Proof) -> None:
    barrier = Barrier(2)

    def decide(by_moderator: bool) -> tuple[int, str | None]:
        close_old_connections()
        try:
            service = proof.service()
            with connection.cursor() as cursor:
                cursor.execute("select pg_backend_pid()")
                backend = cursor.fetchone()[0]
            barrier.wait(timeout=10)
            if by_moderator:
                public_id = service.approve_candidate(
                    operations.Moderator("synthetic-moderator"),
                    submitted.case,
                    submitted.revision,
                )
            else:
                public_id = service.confirm_parental_authorization(
                    submitted.token
                ).public_id
            return backend, public_id
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        approval = pool.submit(decide, True)
        confirmation = pool.submit(decide, False)
        moderator_backend, moderator_result = approval.result(timeout=15)
        parent_backend, parent_result = confirmation.result(timeout=15)
    assert moderator_backend != parent_backend
    assert [result for result in (moderator_result, parent_result) if result] == ["1"]
    assert [entry.name for entry in proof.journal.glob("*.json")] == ["1.json"]
    published = proof.read("1")
    assert published is not None and published.body == SOURCE
