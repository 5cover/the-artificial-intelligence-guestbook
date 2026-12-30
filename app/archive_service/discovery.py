"""Browse only the allow-listed, currently eligible public projection."""

from dataclasses import dataclass
from typing import Any

from django.conf import settings
from django.db import connections

PAGE_SIZE = 20


@dataclass(frozen=True)
class DiscoveryPage:
    records: list[dict[str, Any]]
    total: int
    page: int
    languages: list[str]
    periods: list[int]
    relationships: list[str]


def browse(
    *, query: str, language: str, period: int | None, relationship: str, page: int
) -> DiscoveryPage:
    """Select public records and public filter values under the caller's gate lock.

    Search uses the rendered body and chosen public name, with the PostgreSQL
    stemmer appropriate to each testimony. All values are SQL parameters; neither
    account fields nor a private model are read. The caller must keep the edition
    gate locked until these results have been assembled, so a completed hide or
    withdrawal cannot race this multi-query snapshot.
    """
    alias = settings.PUBLIC_READ_DATABASE
    where = ["true"]
    arguments: list[str | int] = []
    configuration = (
        "(case lower(split_part(language, '-', 1)) "
        "when 'fr' then 'french' when 'en' then 'english' else 'simple' end)::regconfig"
    )
    vector = f"to_tsvector({configuration}, coalesce(search_text, '') || ' ' || coalesce(display_name, ''))"
    rank = ""
    rank_arguments: list[str] = []
    if query:
        search = f"websearch_to_tsquery({configuration}, %s)"
        where.append(f"{vector} @@ {search}")
        arguments.append(query)
        rank = f"ts_rank({vector}, {search}) desc, "
        rank_arguments.append(query)
    if language:
        where.append("language = %s")
        arguments.append(language)
    if period is not None:
        where.append("edition_period = %s")
        arguments.append(period)
    if relationship:
        where.append("%s = any(relationship_to_ai)")
        arguments.append(relationship)
    predicate = " and ".join(where)
    with connections[alias].cursor() as cursor:
        cursor.execute(
            f"select count(*) from archive_public_testimony where {predicate}",
            arguments,
        )
        total_row = cursor.fetchone()
        assert total_row is not None
        total = int(total_row[0])
        cursor.execute(
            "select public_id, published_on, language, identity_mode, display_name, "
            "body, search_text from archive_public_testimony "
            f"where {predicate} order by {rank}published_on desc, public_id::bigint desc "
            "limit %s offset %s",
            [*arguments, *rank_arguments, PAGE_SIZE, (page - 1) * PAGE_SIZE],
        )
        rows = cursor.fetchall()
        cursor.execute(
            "select distinct language from archive_public_testimony order by language"
        )
        languages = [row[0] for row in cursor.fetchall()]
        cursor.execute(
            "select distinct edition_period from archive_public_testimony order by edition_period desc"
        )
        periods = [row[0] for row in cursor.fetchall()]
        cursor.execute(
            "select distinct unnest(relationship_to_ai) as value "
            "from archive_public_testimony order by value"
        )
        relationships = [row[0] for row in cursor.fetchall()]
    records = [
        {
            "public_id": public_id,
            "published_on": published_on,
            "language": record_language,
            "attribution": "" if identity_mode == "anonymous" else name,
            "body": body,
            "search_text": search_text,
        }
        for public_id, published_on, record_language, identity_mode, name, body, search_text in rows
    ]
    return DiscoveryPage(records, total, page, languages, periods, relationships)
