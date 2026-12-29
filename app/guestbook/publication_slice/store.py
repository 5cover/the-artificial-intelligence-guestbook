"""PostgreSQL adapter for the isolated publication proof."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from django.db.backends.base.base import BaseDatabaseWrapper

from .domain import PublicationRefused, Refusal, ReviewFacts


@dataclass(frozen=True)
class Candidate:
    testimony_id: int
    facts: ReviewFacts
    body: str
    language: str


class PublicationStore:
    def __init__(self, db: BaseDatabaseWrapper) -> None:
        self.db = db

    def approval_target(self, case: UUID) -> int:
        with self.db.cursor() as cursor:
            cursor.execute(
                "select id from publication_slice_testimony where case_locator = %s",
                [case],
            )
            row = cursor.fetchone()
        if row is None:
            raise PublicationRefused(Refusal.STALE)
        return int(row[0])

    def parent_target(self, digest: bytes) -> tuple[int, UUID]:
        with self.db.cursor() as cursor:
            cursor.execute(
                """
                select r.testimony_id, p.revision
                from publication_slice_parent_request p
                join publication_slice_revision r on r.locator = p.revision
                where p.token_digest = %s
                """,
                [digest],
            )
            row = cursor.fetchone()
        if row is None:
            raise PublicationRefused(Refusal.INVALID_LINK)
        return int(row[0]), row[1]

    def lock_candidate(self, testimony_id: int) -> Candidate:
        if not self.db.in_atomic_block:
            raise RuntimeError("Locking a candidate requires an open transaction")
        with self.db.cursor() as cursor:
            cursor.execute(
                "select id from publication_slice_testimony where id = %s for update",
                [testimony_id],
            )
            if cursor.fetchone() is None:
                raise PublicationRefused(Refusal.STALE)
        return self.read_candidate(testimony_id)

    def read_candidate(self, testimony_id: int) -> Candidate:
        with self.db.cursor() as cursor:
            cursor.execute(
                """
                select r.locator, t.public_id is null, t.active_hold is not null,
                       m.id is not null, c.parental_consent_at is not null,
                       p.token_digest, p.expires_at,
                       coalesce(lower(trim(p.email)) = lower(trim(t.contributor_email)), false),
                       r.body, r.language
                from publication_slice_testimony t
                join publication_slice_revision r on r.testimony_id = t.id
                join publication_slice_consent c on c.revision = r.locator
                left join publication_slice_moderation m
                    on m.revision = r.locator and m.decision = 'approve'
                left join publication_slice_parent_request p on p.revision = r.locator
                where t.id = %s
                order by r.sequence desc
                limit 1
                """,
                [testimony_id],
            )
            row = cursor.fetchone()
        if row is None:
            raise PublicationRefused(Refusal.STALE)
        facts = ReviewFacts(
            candidate=row[0],
            submitted=row[1],
            held=row[2],
            approved=row[3],
            parent_confirmed=row[4],
            parental_request_digest=row[5],
            parental_request_expires_at=row[6],
            parent_address_matches_contributor=row[7],
        )
        return Candidate(testimony_id, facts, body=row[8], language=row[9])

    def record_approval(
        self, candidate: Candidate, moderator_id: str, now: datetime
    ) -> None:
        with self.db.cursor() as cursor:
            cursor.execute(
                """
                insert into publication_slice_moderation
                    (testimony_id, revision, actor, decision, decided_at)
                values (%s, %s, %s, 'approve', %s)
                """,
                [
                    candidate.testimony_id,
                    candidate.facts.candidate,
                    moderator_id,
                    now,
                ],
            )

    def queue_contributor_message(self, candidate: Candidate, message: str) -> None:
        with self.db.cursor() as cursor:
            cursor.execute(
                """
                insert into publication_slice_message_intent (revision, message, locale)
                select %s, %s, contributor_locale
                from publication_slice_testimony where id = %s
                """,
                [candidate.facts.candidate, message, candidate.testimony_id],
            )

    def consume_parent_request(
        self, revision: UUID, withdrawal_digest: bytes, now: datetime
    ) -> None:
        with self.db.cursor() as cursor:
            cursor.execute(
                """
                update publication_slice_consent
                set parental_consent_at = %s, parental_method = 'email-link', withdrawal_digest = %s
                where revision = %s
                """,
                [now, withdrawal_digest, revision],
            )
            cursor.execute(
                "delete from publication_slice_parent_request where revision = %s",
                [revision],
            )

    def allocate_public_id(self) -> str:
        with self.db.cursor() as cursor:
            cursor.execute("select nextval('publication_slice_public_id_seq')")
            allocated = cursor.fetchone()
        assert allocated is not None
        return str(allocated[0])

    def publish(self, candidate: Candidate, public_id: str, now: datetime) -> None:
        with self.db.cursor() as cursor:
            cursor.execute(
                """
                update publication_slice_revision set revision_number = 1, live_at = %s
                where locator = %s
                """,
                [now, candidate.facts.candidate],
            )
            cursor.execute(
                """
                update publication_slice_testimony set baseline = %s, public_id = %s,
                    published_at = %s where id = %s
                """,
                [candidate.facts.candidate, public_id, now, candidate.testimony_id],
            )
