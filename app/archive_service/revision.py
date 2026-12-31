"""Derive a privacy revision from frozen public records, never from live data."""

from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal

from .records import FrozenRecords, validate_snapshot


@dataclass(frozen=True)
class PrivacyCorrection:
    """An already authorized correction to one record in the predecessor."""

    public_id: str
    action: Literal["withdraw", "omit", "replace"]
    replacement: dict[str, Any] | None = None
    affected_editions: tuple[str, ...] = ()


def revise_snapshot(
    predecessor: FrozenRecords,
    edition_id: str,
    corrections: tuple[PrivacyCorrection, ...],
    generated_on: date,
    schema_dir: Path,
) -> FrozenRecords:
    """Apply explicit corrections without refreshing unrelated testimonies.

    The caller must establish the authority and safety of every correction and
    replacement and supply the complete known released-edition membership for
    each withdrawal, including when its content has already been purged from
    the stored predecessor. This operation neither activates the resulting edition nor
    disables or deletes hosted bytes. The predecessor and supplied replacements
    are not mutated. A withdrawal creates a tombstone/list entry; omission and
    replacement do not declare withdrawal. Validation failure returns nothing.
    """
    validate_snapshot(predecessor, schema_dir)
    old_parts = predecessor.edition_id.split(".")
    if len(old_parts) != 2 or not all(
        part.isascii() and part.isdigit() for part in old_parts
    ):
        raise ValueError("predecessor must be a production edition")
    if edition_id != f"{old_parts[0]}.{int(old_parts[1]) + 1}":
        raise ValueError("privacy revision must immediately follow its predecessor")
    by_id = {record["public_id"]: record for record in predecessor.testimonies}
    requested: dict[str, PrivacyCorrection] = {}
    for correction in corrections:
        if correction.public_id in requested:
            raise ValueError("duplicate correction target")
        if correction.public_id not in by_id and correction.action != "withdraw":
            raise ValueError("absent correction target")
        if correction.action not in {"withdraw", "omit", "replace"}:
            raise ValueError("unknown privacy correction")
        if (correction.action == "replace") != (correction.replacement is not None):
            raise ValueError("replacement must accompany only a replacement action")
        if correction.action == "withdraw":
            if predecessor.edition_id not in correction.affected_editions:
                raise ValueError("withdrawal requires the known affected edition IDs")
        elif correction.affected_editions:
            raise ValueError("only withdrawal records affected edition IDs")
        requested[correction.public_id] = correction
    withdrawals = deepcopy(predecessor.withdrawals)
    withdrawals["generated_on"] = generated_on.isoformat()
    withdrawal_map = {item["public_id"]: item for item in withdrawals["withdrawals"]}
    for withdrawal in requested.values():
        if withdrawal.action == "withdraw":
            item = withdrawal_map.setdefault(
                withdrawal.public_id,
                {"public_id": withdrawal.public_id, "editions": []},
            )
            item["editions"] = sorted(
                set(item["editions"]) | set(withdrawal.affected_editions)
            )
    records: list[dict[str, Any]] = []
    for public_id, original in by_id.items():
        selected = requested.get(public_id)
        if selected is not None and selected.action in {"withdraw", "omit"}:
            continue
        if selected is not None:
            assert selected.replacement is not None
            record = deepcopy(selected.replacement)
            if (
                record.get("public_id") != public_id
                or record.get("edition_id") != edition_id
            ):
                raise ValueError(
                    "replacement must target the same testimony and new edition"
                )
            citation = record.get("citation")
            if not isinstance(citation, str) or not citation.endswith(
                f" Time capsule {edition_id}."
            ):
                raise ValueError("replacement citation does not identify its edition")
        else:
            record = deepcopy(original)
            suffix = f" Time capsule {predecessor.edition_id}."
            citation = record.get("citation")
            if not isinstance(citation, str) or not citation.endswith(suffix):
                raise ValueError("predecessor citation does not identify its edition")
            record["citation"] = (
                citation[: -len(suffix)] + f" Time capsule {edition_id}."
            )
            record["edition_id"] = edition_id
        records.append(record)
    withdrawals["withdrawals"] = [
        withdrawal_map[key] for key in sorted(withdrawal_map, key=int)
    ]
    snapshot = FrozenRecords(
        edition_id=edition_id,
        testimonies=tuple(records),
        withdrawals=withdrawals,
        context=deepcopy(predecessor.context),
        references=deepcopy(predecessor.references),
    )
    validate_snapshot(snapshot, schema_dir)
    return snapshot
