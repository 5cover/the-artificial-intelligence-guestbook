"""Business decisions for the first publication of an under-16 testimony."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from hmac import compare_digest
from uuid import UUID


class Refusal(StrEnum):
    STALE = "stale-candidate"
    HELD = "held"
    WRONG_STATE = "wrong-state"
    INVALID_LINK = "invalid-link"


class PublicationRefused(Exception):
    def __init__(self, reason: Refusal) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class ReviewFacts:
    candidate: UUID
    submitted: bool
    held: bool
    approved: bool
    parent_confirmed: bool
    parental_request_digest: bytes | None
    parental_request_expires_at: datetime | None
    parent_address_matches_contributor: bool

    def _require_reviewable(self, expected: UUID) -> None:
        if self.candidate != expected:
            raise PublicationRefused(Refusal.STALE)
        if self.held:
            raise PublicationRefused(Refusal.HELD)
        if not self.submitted:
            raise PublicationRefused(Refusal.WRONG_STATE)

    def check_parent_link(self, expected: UUID, digest: bytes, now: datetime) -> None:
        self._require_reviewable(expected)
        if (
            self.parent_confirmed
            or self.parental_request_expires_at is None
            or now >= self.parental_request_expires_at
            or self.parent_address_matches_contributor
            or self.parental_request_digest is None
            or not compare_digest(self.parental_request_digest, digest)
        ):
            raise PublicationRefused(Refusal.INVALID_LINK)

    def record_approval(self, expected: UUID) -> "FirstPublication":
        self._require_reviewable(expected)
        if self.approved:
            raise PublicationRefused(Refusal.WRONG_STATE)
        return FirstPublication(approved=True, parent_confirmed=self.parent_confirmed)

    def record_parent_confirmation(
        self, expected: UUID, digest: bytes, now: datetime
    ) -> "FirstPublication":
        self.check_parent_link(expected, digest, now)
        return FirstPublication(approved=self.approved, parent_confirmed=True)


@dataclass(frozen=True)
class FirstPublication:
    approved: bool
    parent_confirmed: bool

    @property
    def ready(self) -> bool:
        return self.approved and self.parent_confirmed
