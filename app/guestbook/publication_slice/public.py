"""The proof's public query has no write connection or private-row fallback."""

import re
from dataclasses import dataclass
from datetime import date

from django.db.backends.base.base import BaseDatabaseWrapper


@dataclass(frozen=True)
class PublicTestimony:
    public_id: str
    body: str
    language: str
    revision_number: int
    live_on: date
    published_on: date
    edition_period: int

    @property
    def url(self) -> str:
        return f"https://theaiguestbook.org/testimonies/{self.public_id}"

    @property
    def citation(self) -> str:
        return (
            f"Anonymous, testimony {self.public_id}, revision {self.revision_number}, "
            f"The Artificial Intelligence Guestbook, {self.live_on.isoformat()}. {self.url}"
        )

    def live_record(self) -> dict[str, object]:
        return {
            "format_version": 0,
            "public_id": self.public_id,
            "url": self.url,
            "language": self.language,
            "published_on": self.published_on.isoformat(),
            "edition_period": self.edition_period,
            "licence": "CC-BY-4.0",
            "citation": self.citation,
            "body_format": "commonmark-0.31.2",
            "body": self.body,
            "revisions": [
                {
                    "revision_number": self.revision_number,
                    "live_on": self.live_on.isoformat(),
                }
            ],
            "identity": {"mode": "anonymous"},
        }


def find_public_testimony(
    reader: BaseDatabaseWrapper, public_id: str
) -> PublicTestimony | None:
    if re.fullmatch(r"[1-9][0-9]*", public_id) is None:
        return None
    with reader.cursor() as cursor:
        cursor.execute(
            """
            select public_id, body, language, revision_number, live_on, published_on, edition_period
            from publication_slice_public
            where public_id = %s
            """,
            [public_id],
        )
        row = cursor.fetchone()
    return PublicTestimony(*row) if row is not None else None
