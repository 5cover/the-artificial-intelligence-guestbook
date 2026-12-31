"""Validate frozen public edition records without consulting the operational database."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unicodedata import category, normalize

from jsonschema import Draft202012Validator, FormatChecker  # type: ignore[import-untyped]
from referencing import Registry, Resource


@dataclass(frozen=True)
class FrozenRecords:
    """An edition's public records captured under the application's snapshot boundary.

    Callers must establish publication eligibility and permitted field provenance before
    constructing this value. Schema validation checks structure, not authority or privacy.
    """

    edition_id: str
    testimonies: tuple[dict[str, Any], ...]
    withdrawals: dict[str, Any]
    context: tuple[dict[str, Any], ...] = ()
    references: tuple[dict[str, Any], ...] = ()


def index_entry(record: dict[str, Any]) -> dict[str, Any]:
    """Return the allowed index representation of a validated public record.

    The source is already eligible and contains only public fields. The index
    never carries a body, citation, or revision history.
    """
    fields = (
        "public_id",
        "url",
        "language",
        "published_on",
        "edition_period",
        "licence",
        "identity",
        "authorship",
        "structured",
    )
    return {key: deepcopy(record[key]) for key in fields if key in record}


def _validate_text_fields(record: dict[str, Any], name: str) -> None:
    def fields(
        values: dict[str, Any], lines: tuple[str, ...], texts: tuple[str, ...]
    ) -> None:
        for field in lines + texts:
            if field not in values:
                continue
            value = values[field]
            if (
                value != normalize("NFC", value)
                or (field in lines and value != value.strip())
                or any(
                    category(char) == "Cc" and (field in lines or char != "\n")
                    for char in value
                )
            ):
                raise ValueError(f"Invalid domain text in {name}.{field}")

    def authorship(values: dict[str, Any]) -> None:
        fields(
            values,
            (
                "uses_note",
                "provider",
                "product",
                "model",
                "model_version",
                "mode_or_setting",
            ),
            ("inputs", "workflow", "changes_after", "comment"),
        )

    if name == "testimony":
        fields(record, (), ("body",))
        fields(
            record["identity"],
            ("display_name", "region", "profession", "organization"),
            (),
        )
        for revision in record["revisions"]:
            fields(revision, ("summary",), ())
        structured = record.get("structured", {})
        fields(structured, (), ("prediction",))
        for tool in structured.get("tools_used", []):
            fields({"tool": tool}, ("tool",), ())
    elif name == "context":
        fields(record, ("title", "period"), ("body",))
        for source in record.get("sources", []):
            fields({"source": source}, (), ("source",))
        for item in record.get("history", []):
            fields(item, ("summary",), ())
    elif name == "reference":
        fields(
            record,
            ("name", "role", "category", "operator"),
            ("description", "last_known_status", "licence", "notes"),
        )
    if name in ("testimony", "context") and "authorship" in record:
        authorship(record["authorship"])


def validate_snapshot(snapshot: FrozenRecords, schema_dir: Path) -> dict[str, Any]:
    """Validate records offline and return the numerically ordered edition index.

    The edition ID must match every testimony; duplicate testimony IDs are rejected.
    Validation failure leaves the supplied frozen records unchanged and creates no files.
    It does not substitute for checking the source data's eligibility or field policies.
    """
    names = ("testimony", "index", "withdrawals", "context", "reference")
    schemas: dict[str, dict[str, Any]] = {}
    registry: Registry[Any] = Registry()
    for name in names:
        schema: dict[str, Any] = json.loads(
            (schema_dir / f"{name}.schema.json").read_text(encoding="utf-8")
        )
        Draft202012Validator.check_schema(schema)
        schemas[name] = schema
        registry = registry.with_resource(schema["$id"], Resource.from_contents(schema))

    def validate(name: str, record: dict[str, Any]) -> None:
        Draft202012Validator(
            schemas[name], registry=registry, format_checker=FormatChecker()
        ).validate(record)
        _validate_text_fields(record, name)

    ids: set[str] = set()
    entries: list[dict[str, Any]] = []
    for record in snapshot.testimonies:
        validate("testimony", record)
        if record.get("edition_id") != snapshot.edition_id:
            raise ValueError("Every testimony must belong to this edition")
        public_id = record["public_id"]
        if record["url"] != f"https://theaiguestbook.org/testimonies/{public_id}":
            raise ValueError("Testimony URL must match its public ID")
        if public_id in ids:
            raise ValueError("Duplicate testimony in edition")
        ids.add(public_id)
        entries.append(index_entry(record))
    entries.sort(key=lambda entry: int(entry["public_id"]))
    index = {
        "format_version": 0,
        "edition_id": snapshot.edition_id,
        "testimonies": entries,
    }
    validate("index", index)
    validate("withdrawals", snapshot.withdrawals)
    withdrawal_ids: set[str] = set()
    for withdrawal in snapshot.withdrawals["withdrawals"]:
        public_id = withdrawal["public_id"]
        if public_id in withdrawal_ids or public_id in ids:
            raise ValueError(
                "Withdrawal IDs must be unique and absent from testimonies"
            )
        withdrawal_ids.add(public_id)
    context_keys: set[tuple[str, str]] = set()
    for record in snapshot.context:
        validate("context", record)
        if "history" in record and record["history"][-1]["on"] != record.get(
            "updated_on"
        ):
            raise ValueError("Context history must end on its update date")
        dates = [revision["on"] for revision in record.get("history", [])]
        if dates != sorted(dates):
            raise ValueError("Context history must be oldest first")
        key = (record["slug"], record["language"])
        if key in context_keys:
            raise ValueError("Duplicate context document")
        context_keys.add(key)
    reference_slugs: set[str] = set()
    for record in snapshot.references:
        validate("reference", record)
        slug = record["slug"]
        if slug in reference_slugs:
            raise ValueError("Duplicate reference record")
        reference_slugs.add(slug)
    return index
