"""Read only the database's allow-listed public testimony projections."""

from datetime import date
from typing import Any

from django.db import connections

from core.models import Testimony


class ProjectionRefused(Exception):
    """The selected record cannot safely be represented as public content."""


def _date(value: date) -> str:
    return value.isoformat()


def _row(cursor: Any) -> dict[str, Any] | None:
    values = cursor.fetchone()
    if values is None:
        return None
    return {
        column.name: value
        for column, value in zip(cursor.description, values, strict=True)
    }


def public_record_by_id(
    public_id: str, edition_id: str | None = None, *, using: str = "default"
) -> dict[str, Any]:
    """Project one eligible testimony from views that expose no private columns.

    Call under the edition gate when a consistent multi-query result is required.
    A separate read-only database role may select these views without table access.
    Invalid or ineligible rows are absent from the view and cannot be projected.
    """
    with connections[using].cursor() as cursor:
        cursor.execute(
            "select * from archive_public_testimony where public_id = %s", [public_id]
        )
        source = _row(cursor)
        if source is None:
            raise ProjectionRefused(
                "testimony is not publicly eligible or is incomplete"
            )
        cursor.execute(
            "select revision_number, live_on, summary from archive_public_timeline "
            "where public_id = %s order by revision_number",
            [public_id],
        )
        timeline_rows = cursor.fetchall()
    timeline = []
    for number, live_at, summary in timeline_rows:
        entry: dict[str, Any] = {"revision_number": number, "live_on": _date(live_at)}
        if summary is not None:
            entry["summary"] = summary
        timeline.append(entry)
    if not timeline or timeline[-1]["revision_number"] != source["revision_number"]:
        raise ProjectionRefused("selected revision is absent from public timeline")
    identity = {"mode": source["identity_mode"]}
    for field in (
        "display_name",
        "country",
        "region",
        "profession",
        "activity_domain",
        "organization",
        "organization_type",
        "link",
    ):
        if source[field] is not None:
            identity[field] = source[field]
    url = f"https://theaiguestbook.org/testimonies/{public_id}"
    attribution = (
        "Anonymous"
        if source["identity_mode"] == "anonymous"
        else source["display_name"]
    )
    citation = (
        f"{attribution}, testimony {public_id}, revision {source['revision_number']}, "
        f"The Artificial Intelligence Guestbook, {_date(source['live_on'])}. {url}"
    )
    if edition_id is not None:
        citation += f" Time capsule {edition_id}."
    record: dict[str, Any] = {
        "format_version": 0,
        "public_id": public_id,
        "url": url,
        "language": source["language"],
        "published_on": _date(source["published_on"]),
        "edition_period": source["edition_period"],
        "licence": source["licence"],
        "citation": citation,
        "body_format": "commonmark-0.31.2",
        "body": source["body"],
        "revisions": timeline,
        "identity": identity,
    }
    if edition_id is not None:
        record["edition_id"] = edition_id
    if source["authorship_uses"] is not None:
        if not source["authorship_uses"] or source["authorship_partial"] is None:
            raise ProjectionRefused("authorship disclosure is incomplete")
        authorship = {
            "uses": source["authorship_uses"],
            "partial": source["authorship_partial"],
        }
        for name in (
            "uses_note",
            "provider",
            "product",
            "model",
            "model_version",
            "mode_or_setting",
            "inputs",
            "workflow",
            "changes_after",
            "comment",
        ):
            value = source["authorship_" + name]
            if value is not None:
                authorship[name] = value
        record["authorship"] = authorship
    structured = {
        name: source[name]
        for name in (
            "relationship_to_ai",
            "ai_use_frequency",
            "attitude",
            "tools_used",
            "prediction",
            "prediction_horizon",
        )
        if source[name] is not None
    }
    if structured:
        record["structured"] = structured
    return record


def public_record(
    testimony: Testimony, edition_id: str | None = None
) -> dict[str, Any]:
    """Resolve an internal testimony through the same public view as live reads."""
    if testimony.public_id is None:
        raise ProjectionRefused("testimony has no public identifier")
    return public_record_by_id(testimony.public_id, edition_id)


def public_status(public_id: str, *, using: str = "default") -> str:
    """Return public, withdrawn, or missing without private testimony access."""
    with connections[using].cursor() as cursor:
        cursor.execute(
            "select 1 from archive_public_testimony where public_id = %s", [public_id]
        )
        if cursor.fetchone() is not None:
            return "public"
        cursor.execute(
            "select 1 from archive_public_withdrawn where public_id = %s", [public_id]
        )
        return "withdrawn" if cursor.fetchone() is not None else "missing"
