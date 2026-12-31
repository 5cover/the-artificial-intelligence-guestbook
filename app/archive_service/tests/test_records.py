import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker  # type: ignore[import-untyped]
from jsonschema.exceptions import ValidationError  # type: ignore[import-untyped]

from archive_service.records import FrozenRecords, validate_snapshot

SCHEMAS = Path(__file__).resolve().parents[3] / "archive" / "schema"


def example_record(public_id: str) -> dict[str, object]:
    return {
        "format_version": 0,
        "edition_id": "2027.0",
        "public_id": public_id,
        "url": f"https://theaiguestbook.org/testimonies/{public_id}",
        "language": "en",
        "published_on": "2027-01-01",
        "edition_period": 2027,
        "licence": "CC-BY-4.0",
        "citation": "Example citation",
        "body_format": "commonmark-0.31.2",
        "body": "Example body",
        "revisions": [{"revision_number": 1, "live_on": "2027-01-01"}],
        "identity": {"mode": "anonymous"},
    }


def snapshot(*records: dict[str, object]) -> FrozenRecords:
    return FrozenRecords(
        edition_id="2027.0",
        testimonies=records,
        withdrawals={
            "format_version": 0,
            "generated_on": "2028-01-01",
            "withdrawals": [],
        },
    )


def test_index_is_numeric_and_excludes_body_and_timeline() -> None:
    index = validate_snapshot(
        snapshot(example_record("10"), example_record("2")), SCHEMAS
    )
    assert [entry["public_id"] for entry in index["testimonies"]] == ["2", "10"]
    assert "body" not in index["testimonies"][0]
    assert "revisions" not in index["testimonies"][0]


def test_index_metadata_does_not_alias_frozen_input() -> None:
    record = example_record("1")
    index = validate_snapshot(snapshot(record), SCHEMAS)
    index["testimonies"][0]["identity"]["mode"] = "pseudonym"
    assert record["identity"] == {"mode": "anonymous"}


def test_private_fields_and_duplicate_ids_are_rejected() -> None:
    invalid = example_record("1")
    invalid["contributor_email"] = "private@example.org"
    with pytest.raises(ValidationError):
        validate_snapshot(snapshot(invalid), SCHEMAS)
    with pytest.raises(ValueError, match="Duplicate"):
        validate_snapshot(snapshot(example_record("1"), example_record("1")), SCHEMAS)


def test_mismatched_edition_is_rejected() -> None:
    invalid = example_record("1")
    invalid["edition_id"] = "2028.0"
    with pytest.raises(ValueError, match="belong"):
        validate_snapshot(snapshot(invalid), SCHEMAS)


def test_testimony_url_must_match_public_id() -> None:
    invalid = example_record("1")
    invalid["url"] = "https://theaiguestbook.org/testimonies/2"
    with pytest.raises(ValueError, match="URL must match"):
        validate_snapshot(snapshot(invalid), SCHEMAS)


def test_context_history_must_end_on_update_date() -> None:
    from dataclasses import replace

    context = {
        "format_version": 0,
        "slug": "example",
        "language": "en",
        "title": "Example",
        "period": "2027",
        "body": "Example",
        "published_on": "2027-01-01",
        "updated_on": "2027-02-01",
        "history": [{"on": "2027-02-01", "summary": "Updated"}],
        "sources": [],
    }
    validate_snapshot(replace(snapshot(), context=(context,)), SCHEMAS)
    context["updated_on"] = "2027-03-01"
    with pytest.raises(ValueError, match="history must end"):
        validate_snapshot(replace(snapshot(), context=(context,)), SCHEMAS)
    del context["updated_on"]
    with pytest.raises(ValueError, match="history must end"):
        validate_snapshot(replace(snapshot(), context=(context,)), SCHEMAS)


def test_context_history_must_be_oldest_first() -> None:
    from dataclasses import replace

    history = [
        {"on": "2027-01-01", "summary": "First"},
        {"on": "2027-02-01", "summary": "Second"},
        {"on": "2027-03-01", "summary": "Third"},
    ]
    context = {
        "format_version": 0,
        "slug": "history",
        "language": "en",
        "title": "History",
        "period": "2027",
        "body": "Context",
        "published_on": "2027-01-01",
        "updated_on": "2027-03-01",
        "sources": [],
        "history": history,
    }
    validate_snapshot(replace(snapshot(), context=(context,)), SCHEMAS)
    history[0], history[1] = history[1], history[0]
    with pytest.raises(ValueError, match="oldest first"):
        validate_snapshot(replace(snapshot(), context=(context,)), SCHEMAS)


def test_invalid_calendar_date_is_rejected() -> None:
    invalid = example_record("1")
    invalid["published_on"] = "2027-02-31"
    with pytest.raises(ValidationError):
        validate_snapshot(snapshot(invalid), SCHEMAS)
    valid = example_record("1")
    valid["published_on"] = "2028-02-29"
    validate_snapshot(snapshot(valid), SCHEMAS)


def test_structured_prediction_and_tool_limits() -> None:
    record = example_record("1")
    record["structured"] = {
        "prediction": "x" * 2000,
        "prediction_horizon": 2030,
        "tools_used": ["x" * 100],
    }
    validate_snapshot(snapshot(record), SCHEMAS)
    for structured in (
        {"prediction_horizon": 2030},
        {"prediction": "x" * 2001},
        {"tools_used": ["x" * 101]},
    ):
        record["structured"] = structured
        with pytest.raises(ValidationError):
            validate_snapshot(snapshot(record), SCHEMAS)


@pytest.mark.parametrize(
    ("name", "section", "field"),
    [
        ("testimony", "$defs", "date"),
        ("context", "$defs", "date"),
        ("reference", "properties", "verified_on"),
        ("withdrawals", "properties", "generated_on"),
        ("registry", "$defs", "date"),
    ],
)
def test_date_schemas_reject_impossible_dates(
    name: str, section: str, field: str
) -> None:
    schema = json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(
        schema[section][field], format_checker=FormatChecker()
    )
    assert not validator.is_valid("2027-02-31")
    assert validator.is_valid("2028-02-29")


def test_bag_build_preserves_canonical_data_and_refuses_overwrite(
    tmp_path: Path,
) -> None:
    from datetime import date

    from archive_service.bag import EditionMaterial, build_bag

    material = EditionMaterial(
        snapshot=snapshot(example_record("2")),
        rendered_files={
            "README.txt": "English",
            "README.fr.txt": "French",
            "LICENSE.txt": "Licence",
            "CHANGELOG.txt": "First edition",
            "schema/README.txt": "Schema",
            "html/index.html": "Index",
            "provenance.json": "{}",
            "testimonies/2.txt": "Example body",
            "html/testimonies/2.html": "Example body",
        },
        built_on=date(2028, 1, 1),
        cutoff=date(2027, 12, 31),
        supersedes=None,
    )
    from dataclasses import replace

    invalid = example_record("3")
    invalid["body"] = "Invalid\ttext"
    invalid_destination = tmp_path / "invalid-edition"
    with pytest.raises(ValueError, match="domain text"):
        build_bag(
            replace(material, snapshot=snapshot(invalid)), invalid_destination, SCHEMAS
        )
    assert not invalid_destination.exists()
    destination = tmp_path / "edition"
    build_bag(material, destination, SCHEMAS)
    assert (destination / "data/testimonies/2.json").is_file()
    assert (destination / "manifest-sha512.txt").is_file()
    with pytest.raises(FileExistsError):
        build_bag(material, destination, SCHEMAS)
    assert (destination / "data/testimonies/2.json").is_file()


def test_bag_isolates_nested_records_and_renderings_at_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import date

    import archive_service.bag as bag

    record = example_record("2")
    identity = record["identity"]
    assert isinstance(identity, dict)
    frozen = snapshot(record)
    renderings = {
        "README.txt": "English",
        "README.fr.txt": "French",
        "LICENSE.txt": "Licence",
        "CHANGELOG.txt": "First edition",
        "schema/README.txt": "Schema",
        "html/index.html": "Index",
        "provenance.json": "{}",
        "testimonies/2.txt": "Example body",
        "html/testimonies/2.html": "Example body",
    }
    material = bag.EditionMaterial(
        snapshot=frozen,
        rendered_files=renderings,
        built_on=date(2028, 1, 1),
        cutoff=date(2027, 12, 31),
        supersedes=None,
    )
    original_validate = validate_snapshot

    def mutate_input(records: FrozenRecords, directory: Path) -> dict[str, object]:
        record["body"] = "Changed body"
        identity["mode"] = "pseudonym"
        identity["display_name"] = "Changed"
        frozen.withdrawals["generated_on"] = "2028-01-02"
        renderings["testimonies/2.txt"] = "Changed body"
        return original_validate(records, directory)

    monkeypatch.setattr(bag, "validate_snapshot", mutate_input)
    destination = bag.build_bag(material, tmp_path / "edition", SCHEMAS)
    data = destination / "data"
    testimony = json.loads((data / "testimonies/2.json").read_text(encoding="utf-8"))
    index = json.loads((data / "index.json").read_text(encoding="utf-8"))
    withdrawals = json.loads((data / "withdrawals.json").read_text(encoding="utf-8"))
    assert testimony["body"] == "Example body"
    assert testimony["identity"] == {"mode": "anonymous"}
    assert index["testimonies"][0]["identity"] == testimony["identity"]
    assert withdrawals["generated_on"] == "2028-01-01"
    assert (data / "testimonies/2.txt").read_text(encoding="utf-8") == "Example body\n"


def test_rehearsal_cutoff_and_annual_cutoff_rules(tmp_path: Path) -> None:
    from dataclasses import replace
    from datetime import date

    from archive_service.bag import EditionMaterial, build_bag

    empty = snapshot()
    material = EditionMaterial(
        snapshot=replace(empty, edition_id="2027-rehearsal.1"),
        rendered_files={
            name: "example"
            for name in (
                "README.txt",
                "README.fr.txt",
                "LICENSE.txt",
                "CHANGELOG.txt",
                "schema/README.txt",
                "html/index.html",
                "provenance.json",
            )
        },
        built_on=date(2027, 7, 1),
        cutoff=date(2027, 6, 30),
        supersedes=None,
    )
    assert build_bag(material, tmp_path / "rehearsal", SCHEMAS).is_dir()
    with pytest.raises(ValueError, match="end of its edition year"):
        build_bag(replace(material, snapshot=empty), tmp_path / "annual", SCHEMAS)
    with pytest.raises(ValueError, match="on or before"):
        build_bag(
            replace(material, built_on=material.cutoff), tmp_path / "early", SCHEMAS
        )
    with pytest.raises(ValueError, match="in its edition year"):
        build_bag(
            replace(material, cutoff=date(2026, 6, 30)), tmp_path / "year", SCHEMAS
        )


def test_bag_rejects_schemas_changed_after_initial_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import shutil
    from datetime import date

    import archive_service.bag as bag

    schema_dir = tmp_path / "schemas"
    shutil.copytree(SCHEMAS, schema_dir)
    original_validate = validate_snapshot

    def change_schema_after_validation(
        records: FrozenRecords, directory: Path
    ) -> dict[str, object]:
        index = original_validate(records, directory)
        if directory == schema_dir:
            path = schema_dir / "index.schema.json"
            schema = json.loads(path.read_text(encoding="utf-8"))
            schema["not"] = {}
            path.write_text(json.dumps(schema), encoding="utf-8")
        return index

    monkeypatch.setattr(bag, "validate_snapshot", change_schema_after_validation)
    material = bag.EditionMaterial(
        snapshot=snapshot(),
        rendered_files={
            name: "example"
            for name in (
                "README.txt",
                "README.fr.txt",
                "LICENSE.txt",
                "CHANGELOG.txt",
                "schema/README.txt",
                "html/index.html",
                "provenance.json",
            )
        },
        built_on=date(2028, 1, 1),
        cutoff=date(2027, 12, 31),
        supersedes=None,
    )
    destination = tmp_path / "edition"
    with pytest.raises(ValidationError):
        bag.build_bag(material, destination, schema_dir)
    assert not destination.exists()


@pytest.mark.parametrize(
    "value", ["Cafe\u0301", "bad\ttext", "bad\x7ftext", "bad\u0085text"]
)
def test_domain_text_rejects_non_nfc_and_controls(value: str) -> None:
    record = example_record("1")
    record["body"] = value
    with pytest.raises(ValueError, match="domain text"):
        validate_snapshot(snapshot(record), SCHEMAS)
    assert record["body"] == value


@pytest.mark.parametrize(
    "value", [" leading", "trailing\u00a0", "two\nlines", "bad\ttext", "Cafe\u0301"]
)
def test_domain_line_rejects_whitespace_controls_and_non_nfc(value: str) -> None:
    record = example_record("1")
    record["structured"] = {"tools_used": [value]}
    with pytest.raises(ValueError, match="domain text"):
        validate_snapshot(snapshot(record), SCHEMAS)


def test_domain_text_accepts_nfc_multiline_and_format_characters() -> None:
    record = example_record("1")
    record["body"] = "Caf\u00e9\n\u0645\u0631\u062d\u0628\u0627\u200f"
    record["structured"] = {"prediction": " first\nlast ", "tools_used": ["Caf\u00e9"]}
    validate_snapshot(snapshot(record), SCHEMAS)


def test_context_and_reference_domain_fields_are_checked() -> None:
    from dataclasses import replace

    context = {
        "format_version": 0,
        "slug": "example",
        "language": "en",
        "title": "Example",
        "period": "2027",
        "body": "Example",
        "published_on": "2027-01-01",
        "sources": ["Source\ncontinued"],
    }
    reference = {
        "format_version": 0,
        "slug": "example",
        "name": "Example",
        "role": "Reading",
        "category": "Example",
        "operator": "Operator",
        "homepage": "https://example.org",
        "description": "Description\ncontinued",
        "verified_on": "2027-01-01",
        "last_known_status": "Available",
        "licence": "Not stated",
        "notes": "None",
    }
    frozen = replace(snapshot(), context=(context,), references=(reference,))
    validate_snapshot(frozen, SCHEMAS)
    context["sources"] = ["bad\ttext"]
    with pytest.raises(ValueError, match="domain text"):
        validate_snapshot(frozen, SCHEMAS)
    context["sources"] = []
    reference["name"] = " trailing "
    with pytest.raises(ValueError, match="domain text"):
        validate_snapshot(frozen, SCHEMAS)
