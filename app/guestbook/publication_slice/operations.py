"""Apply one authority's decision and publish only when both have agreed."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from django.db import transaction
from django.utils.timezone import now

from .store import Candidate, PublicationStore


class JournalUnavailable(Exception):
    """The journal did not acknowledge a reservation; do not expose the ID."""


@dataclass(frozen=True)
class Moderator:
    identifier: str


@dataclass(frozen=True)
class Reservation:
    testimony_id: int
    candidate: UUID
    public_id: str
    revision_number: int


@dataclass(frozen=True)
class ParentPreview:
    body: str
    language: str


@dataclass(frozen=True)
class ConfirmationReceipt:
    withdraw_token: str
    public_id: str | None


def token_digest(token: str) -> bytes:
    return sha256(token.encode()).digest()


@dataclass(frozen=True)
class Publication:
    store: PublicationStore
    reserve: Callable[[Reservation], None]

    def approve_candidate(
        self, moderator: Moderator, case: UUID, reviewed: UUID
    ) -> str | None:
        """Record an approval of the reviewed revision, with no implicit parental consent."""
        testimony_id = self.store.approval_target(case)
        with transaction.atomic(using=self.store.db.alias, durable=True):
            candidate = self.store.lock_candidate(testimony_id)
            decision = candidate.facts.record_approval(reviewed)
            at = now()
            self.store.record_approval(candidate, moderator.identifier, at)
            if decision.ready:
                return self._publish(candidate, at)
            self.store.queue_contributor_message(candidate, "approval-awaiting-parent")
            return None

    def preview_parent_request(self, token: str) -> ParentPreview:
        """Allow the holder of a live request to see only the exact current candidate."""
        digest = token_digest(token)
        testimony_id, expected = self.store.parent_target(digest)
        candidate = self.store.read_candidate(testimony_id)
        candidate.facts.check_parent_link(expected, digest, now())
        return ParentPreview(candidate.body, candidate.language)

    def confirm_parental_authorization(self, token: str) -> ConfirmationReceipt:
        """Consume this request, keep evidence without contact data, and publish if approved."""
        digest = token_digest(token)
        testimony_id, expected = self.store.parent_target(digest)
        with transaction.atomic(using=self.store.db.alias, durable=True):
            candidate = self.store.lock_candidate(testimony_id)
            at = now()
            decision = candidate.facts.record_parent_confirmation(expected, digest, at)
            withdraw_token = token_urlsafe(32)
            self.store.consume_parent_request(
                expected, token_digest(withdraw_token), at
            )
            public_id = self._publish(candidate, at) if decision.ready else None
        return ConfirmationReceipt(withdraw_token, public_id)

    def _publish(self, candidate: Candidate, at: datetime) -> str:
        public_id = self.store.allocate_public_id()
        self.reserve(
            Reservation(candidate.testimony_id, candidate.facts.candidate, public_id, 1)
        )
        self.store.publish(candidate, public_id, at)
        self.store.queue_contributor_message(candidate, "first-publication")
        return public_id
