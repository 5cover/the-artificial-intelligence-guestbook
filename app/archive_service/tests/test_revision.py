from copy import deepcopy
from datetime import date

import pytest

from archive_service.records import FrozenRecords
from archive_service.revision import PrivacyCorrection, revise_snapshot
from archive_service.tests.test_records import SCHEMAS, example_record


def frozen() -> FrozenRecords:
    records = [example_record("1"), example_record("2"), example_record("3")]
    for record in records:
        record["citation"] = "Example citation. Time capsule 2027.0."
    return FrozenRecords(
        edition_id="2027.0",
        testimonies=tuple(records),
        withdrawals={
            "format_version": 0,
            "generated_on": "2028-01-01",
            "withdrawals": [],
        },
    )


def test_withdrawal_and_omission_preserve_unrelated_frozen_content() -> None:
    previous = frozen()
    saved = deepcopy(previous)
    result = revise_snapshot(
        previous,
        "2027.1",
        (
            PrivacyCorrection("1", "withdraw", affected_editions=("2027.0",)),
            PrivacyCorrection("2", "omit"),
        ),
        date(2028, 2, 1),
        SCHEMAS,
    )
    assert previous == saved
    assert [record["public_id"] for record in result.testimonies] == ["3"]
    assert result.testimonies[0]["body"] == previous.testimonies[2]["body"]
    assert result.testimonies[0]["citation"].endswith("Time capsule 2027.1.")
    assert result.withdrawals["withdrawals"] == [
        {"public_id": "1", "editions": ["2027.0"]}
    ]


def test_replacement_is_explicit_and_unrelated_content_is_not_refreshed() -> None:
    previous = frozen()
    replacement = deepcopy(previous.testimonies[0])
    replacement.update(
        edition_id="2027.1",
        body="Safe replacement",
        citation="Corrected. Time capsule 2027.1.",
    )
    invalid = deepcopy(replacement)
    invalid["citation"] = "Corrected. Time capsule 2027.0."
    with pytest.raises(ValueError, match="replacement citation"):
        revise_snapshot(
            previous,
            "2027.1",
            (PrivacyCorrection("1", "replace", replacement=invalid),),
            date(2028, 2, 1),
            SCHEMAS,
        )
    result = revise_snapshot(
        previous,
        "2027.1",
        (PrivacyCorrection("1", "replace", replacement),),
        date(2028, 2, 1),
        SCHEMAS,
    )
    assert result.testimonies[0]["body"] == "Safe replacement"
    assert result.testimonies[1]["body"] == previous.testimonies[1]["body"]
    assert result.withdrawals["withdrawals"] == []


def test_withdrawal_survives_prior_purge_of_frozen_payload() -> None:
    previous = frozen()
    purged = FrozenRecords(
        edition_id=previous.edition_id,
        testimonies=previous.testimonies[1:],
        withdrawals=previous.withdrawals,
    )
    result = revise_snapshot(
        purged,
        "2027.1",
        (PrivacyCorrection("1", "withdraw", affected_editions=("2027.0",)),),
        date(2028, 2, 1),
        SCHEMAS,
    )
    assert result.withdrawals["withdrawals"] == [
        {"public_id": "1", "editions": ["2027.0"]}
    ]


def test_invalid_target_or_sequence_cannot_create_a_revision() -> None:
    previous = frozen()
    for target, edition in (("4", "2027.1"), ("1", "2027.2")):
        with pytest.raises(ValueError):
            revise_snapshot(
                previous,
                edition,
                (PrivacyCorrection(target, "withdraw"),),
                date(2028, 2, 1),
                SCHEMAS,
            )
