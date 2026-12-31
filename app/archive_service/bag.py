"""Build a private unsigned edition bag from a validated frozen public snapshot."""

from __future__ import annotations

import json
import shutil
import unicodedata
from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any

import bagit  # type: ignore[import-untyped]

from .records import FrozenRecords, validate_snapshot


@dataclass(frozen=True)
class EditionMaterial:
    """Public renderings and documentation produced from the frozen source records.

    This is not an eligibility or release decision. The caller must capture the records
    coherently and ensure every rendering has the same permitted provenance.
    """

    snapshot: FrozenRecords
    rendered_files: dict[str, str]
    built_on: date
    cutoff: date
    supersedes: str | None


def _text(value: str) -> str:
    return (
        unicodedata.normalize(
            "NFC", value.replace("\r\n", "\n").replace("\r", "\n")
        ).rstrip("\n")
        + "\n"
    )


def _json(value: Any) -> str:
    return _text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))


def build_bag(material: EditionMaterial, destination: Path, schema_dir: Path) -> Path:
    """Write and independently validate an unsigned bag in a new private directory.

    The caller supplies already captured and authorized public data and renderings.
    This operation never makes a bag publicly downloadable or claims it is signed.
    It refuses existing destinations and removes only its own directory on failure.
    Callers must not mutate material while the initial copy is being made.
    """
    material = deepcopy(material)
    snapshot = material.snapshot
    index = validate_snapshot(snapshot, schema_dir)
    if material.built_on <= material.cutoff:
        raise ValueError("An annual edition cannot be built on or before its cutoff")
    year = int(snapshot.edition_id[:4])
    if material.cutoff.year != year:
        raise ValueError("Edition cutoff must be in its edition year")
    if "-rehearsal." not in snapshot.edition_id and material.cutoff != date(
        year, 12, 31
    ):
        raise ValueError("Edition cutoff must be the end of its edition year")
    if "-rehearsal." not in snapshot.edition_id:
        edition_year, revision = snapshot.edition_id.split(".")
        if int(revision) == 0:
            if material.supersedes is not None:
                raise ValueError("Original edition must not supersede another edition")
        else:
            previous = (material.supersedes or "").split(".")
            if (
                len(previous) != 2
                or previous[0] != edition_year
                or not previous[1].isascii()
                or not previous[1].isdigit()
                or int(previous[1]) != int(revision) - 1
            ):
                raise ValueError("Privacy revision must name its immediate predecessor")
    files = dict(material.rendered_files)
    required = {
        "README.txt",
        "README.fr.txt",
        "LICENSE.txt",
        "CHANGELOG.txt",
        "schema/README.txt",
        "html/index.html",
        "provenance.json",
    }
    for record in snapshot.testimonies:
        public_id = record["public_id"]
        required.update(
            {f"testimonies/{public_id}.txt", f"html/testimonies/{public_id}.html"}
        )
    for record in snapshot.context:
        stem = f"context/{record['slug']}.{record['language']}"
        required.update({f"{stem}.md", f"{stem}.txt", f"{stem}.html"})
        if f"{stem}.md" in files and _text(files[f"{stem}.md"]) != _text(
            record["body"]
        ):
            raise ValueError("Context Markdown must match its canonical record")
    for withdrawal in snapshot.withdrawals["withdrawals"]:
        required.add(f"html/testimonies/{withdrawal['public_id']}.html")
    if not required.issubset(files):
        raise ValueError(
            f"Missing required renderings: {sorted(required - files.keys())}"
        )
    if files.keys() - required:
        raise ValueError(f"Unexpected renderings: {sorted(files.keys() - required)}")
    generated: dict[str, str] = {
        "index.json": _json(index),
        "withdrawals.json": _json(snapshot.withdrawals),
    }
    for record in snapshot.testimonies:
        generated[f"testimonies/{record['public_id']}.json"] = _json(record)
    for record in snapshot.context:
        generated[f"context/{record['slug']}.{record['language']}.json"] = _json(record)
    for record in snapshot.references:
        generated[f"references/{record['slug']}.json"] = _json(record)
    for name in ("testimony", "index", "withdrawals", "context", "reference"):
        generated[f"schema/{name}.schema.json"] = (
            schema_dir / f"{name}.schema.json"
        ).read_text(encoding="utf-8")
    if generated.keys() & files.keys():
        raise ValueError("Rendered files must not replace canonical records or schemas")
    files.update(generated)
    destination.mkdir(parents=False, exist_ok=False)
    try:
        for name, value in files.items():
            path = PurePosixPath(name)
            if (
                path.is_absolute()
                or any(part in (".", "..") for part in path.parts)
                or "\\" in name
            ):
                raise ValueError(f"Invalid payload path: {name}")
            target = destination.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(_text(value), encoding="utf-8", newline="\n")
        info = {
            "Source-Organization": "The Artificial Intelligence Guestbook",
            "Contact-Email": "contact@theaiguestbook.org",
            "External-Identifier": f"the-ai-guestbook-{snapshot.edition_id}",
            "External-Description": "Annual edition (time capsule) of The Artificial Intelligence Guestbook, a human time capsule of the AI era.",
            "Bagging-Date": material.built_on.isoformat(),
            "Bag-Group-Identifier": "the-ai-guestbook",
            "Edition-Id": snapshot.edition_id,
            "Edition-Cutoff": material.cutoff.isoformat(),
            "Edition-Supersedes": material.supersedes or "none",
            "Format-Version": "0",
        }
        bagit.make_bag(
            str(destination), bag_info=info, processes=1, checksums=["sha512", "sha256"]
        )
        bagit.Bag(str(destination)).validate()
        for name, expected in generated.items():
            actual = (destination / "data" / name).read_text(encoding="utf-8")
            if actual != _text(expected):
                raise ValueError(f"Canonical record changed while building: {name}")
        if validate_snapshot(snapshot, destination / "data" / "schema") != index:
            raise ValueError("Index changed while building")
    except BaseException:
        shutil.rmtree(destination)
        raise
    return destination
