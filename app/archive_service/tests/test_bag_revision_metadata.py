from datetime import date
from pathlib import Path

import pytest

from archive_service.bag import EditionMaterial, build_bag
from archive_service.records import FrozenRecords
from archive_service.tests.test_records import SCHEMAS


@pytest.mark.parametrize(
    ("edition_id", "supersedes", "valid"),
    [
        ("2027.0", None, True),
        ("2027.0", "2026.0", False),
        ("2027.1", "2027.0", True),
        ("2027.2", "2027.1", True),
        ("2027.2", None, False),
        ("2027.2", "2027.0", False),
        ("2027.2", "2026.1", False),
        ("2027.2", "2027.one", False),
    ],
)
def test_production_bag_names_immediate_predecessor(
    tmp_path: Path, edition_id: str, supersedes: str | None, valid: bool
) -> None:
    snapshot = FrozenRecords(
        edition_id=edition_id,
        testimonies=(),
        withdrawals={
            "format_version": 0,
            "generated_on": "2028-01-01",
            "withdrawals": [],
        },
    )
    material = EditionMaterial(
        snapshot=snapshot,
        rendered_files={
            "README.txt": "English",
            "README.fr.txt": "French",
            "LICENSE.txt": "Licence",
            "CHANGELOG.txt": "Changelog supplied by caller",
            "schema/README.txt": "Schema",
            "html/index.html": "Index",
            "provenance.json": "{}",
        },
        built_on=date(2028, 1, 1),
        cutoff=date(2027, 12, 31),
        supersedes=supersedes,
    )
    destination = tmp_path / "edition"
    if not valid:
        with pytest.raises(ValueError, match="supersede|predecessor"):
            build_bag(material, destination, SCHEMAS)
        assert not destination.exists()
        return
    build_bag(material, destination, SCHEMAS)
    assert f"Edition-Supersedes: {supersedes or 'none'}\n" in (
        destination / "bag-info.txt"
    ).read_text(encoding="utf-8")
