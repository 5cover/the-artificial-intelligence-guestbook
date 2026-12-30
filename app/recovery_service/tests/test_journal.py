from datetime import UTC, datetime
from typing import cast
from uuid import UUID

import pyrage  # type: ignore[import-untyped]
import pytest

from recovery_service.journal import ObjectWriter, RecoveryRecord, append_record

KEY = b"k" * 32


class Writer:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def put_object(self, **kwargs: object) -> dict[str, object]:
        self.calls.append(kwargs)
        return {"VersionId": "version"}

    def get_object_retention(self, **kwargs: object) -> dict[str, object]:
        return {
            "Retention": {
                "Mode": "COMPLIANCE",
                "RetainUntilDate": self.calls[-1]["ObjectLockRetainUntilDate"],
            }
        }


def test_encrypts_each_attempt_and_preserves_operation_identity() -> None:
    identity = pyrage.x25519.Identity.generate()
    record = RecoveryRecord(UUID(int=1), "restriction", "prepared", 1, 23, 45)
    writer = Writer()
    now = datetime(2026, 12, 30, tzinfo=UTC)
    first = append_record(writer, "bucket", str(identity.to_public()), record, now, KEY)
    second = append_record(
        writer, "bucket", str(identity.to_public()), record, now, KEY
    )
    assert first != second
    for call in writer.calls:
        body = cast(bytes, call["Body"])
        assert b'"testimony_id"' not in body
        plaintext = cast(bytes, pyrage.decrypt(body, [identity]))
        assert b'"testimony_id":23' in plaintext
        assert b'"revision_id":45' in plaintext
        assert b'"operation_id":"00000000-0000-0000-0000-000000000001"' in plaintext
        assert call["ObjectLockMode"] == "COMPLIANCE"


def test_requires_version_acknowledgment() -> None:
    class UnversionedWriter:
        def put_object(self, **kwargs: object) -> dict[str, object]:
            return {}

        def get_object_retention(self, **kwargs: object) -> dict[str, object]:
            raise AssertionError("must not check an unversioned upload")

    identity = pyrage.x25519.Identity.generate()
    with pytest.raises(RuntimeError, match="versioned object"):
        append_record(
            cast(ObjectWriter, UnversionedWriter()),
            "bucket",
            str(identity.to_public()),
            RecoveryRecord(UUID(int=1), "erasure", "prepared", 1, 23),
            datetime(2026, 12, 30, tzinfo=UTC),
            KEY,
        )


def test_restriction_requires_exact_revision() -> None:
    with pytest.raises(ValueError, match="exact revision"):
        RecoveryRecord(UUID(int=1), "restriction", "prepared", 1, 23)


def test_exact_receipt_loads_encrypted_record_and_detects_tampering() -> None:
    from io import BytesIO

    from recovery_service.journal import load_record

    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    record = RecoveryRecord(UUID(int=1), "restriction", "prepared", 1, 23, 45)
    receipt = append_record(
        writer, "bucket", str(identity.to_public()), record, datetime.now(UTC), KEY
    )

    class Reader:
        def __init__(self, ciphertext: bytes) -> None:
            self.ciphertext = ciphertext

        def get_object(self, **kwargs: object) -> dict[str, object]:
            assert kwargs["Key"] == receipt.key
            assert kwargs["VersionId"] == receipt.version_id
            return {"Body": BytesIO(self.ciphertext)}

    ciphertext = cast(bytes, writer.calls[0]["Body"])
    assert (
        load_record(Reader(ciphertext), "bucket", receipt, str(identity), KEY) == record
    )
    with pytest.raises(ValueError, match="digest"):
        load_record(Reader(ciphertext + b"x"), "bucket", receipt, str(identity), KEY)


def test_reconciliation_rejects_unconfirmed_and_conflicting_actions() -> None:
    from dataclasses import replace

    from recovery_service.journal import reconcile_records

    prepared = RecoveryRecord(UUID(int=1), "restriction", "prepared", 1, 23, 45)
    with pytest.raises(ValueError, match="ambiguous"):
        reconcile_records([prepared])
    committed = replace(prepared, stage="committed")
    assert reconcile_records([prepared, prepared, committed]) == [committed]
    with pytest.raises(ValueError, match="differs"):
        reconcile_records([prepared, replace(committed, revision_id=46)])
    with pytest.raises(ValueError, match="ordering collision"):
        reconcile_records([prepared, replace(prepared, operation_id=UUID(int=2))])


def test_reservation_survives_without_commit() -> None:
    from recovery_service.journal import reconcile_records

    reservation = RecoveryRecord(
        UUID(int=1), "reservation", "prepared", 1, 23, 45, public_id=6
    )
    assert reconcile_records([reservation]) == [reservation]


def test_unconfirmed_retention_does_not_acknowledge_upload() -> None:
    class UnlockedWriter(Writer):
        def get_object_retention(self, **kwargs: object) -> dict[str, object]:
            return {"Retention": {"Mode": "GOVERNANCE"}}

    identity = pyrage.x25519.Identity.generate()
    writer = UnlockedWriter()
    with pytest.raises(RuntimeError, match="retention was not confirmed"):
        append_record(
            writer,
            "bucket",
            str(identity.to_public()),
            RecoveryRecord(UUID(int=1), "erasure", "prepared", 1, 23),
            datetime.now(UTC),
            KEY,
        )
    assert len(writer.calls) == 1


def test_restore_reads_versions_and_requires_anchor() -> None:
    from io import BytesIO

    from recovery_service.journal import load_current_records

    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    now = datetime.now(UTC).replace(microsecond=0)
    record = RecoveryRecord(
        UUID(int=1), "reservation", "prepared", 1, 23, 45, public_id=6
    )
    receipt = append_record(
        writer, "bucket", str(identity.to_public()), record, now, KEY
    )
    ciphertext = cast(bytes, writer.calls[0]["Body"])

    class Reader:
        def list_object_versions(self, **kwargs: object) -> dict[str, object]:
            return {
                "Versions": [
                    {
                        "Key": receipt.key,
                        "VersionId": receipt.version_id,
                        "LastModified": now,
                    }
                ],
                "IsTruncated": False,
            }

        def get_object_retention(self, **kwargs: object) -> dict[str, object]:
            return writer.get_object_retention(**kwargs)

        def get_object(self, **kwargs: object) -> dict[str, object]:
            return {"Body": BytesIO(ciphertext)}

    assert load_current_records(
        Reader(), "bucket", str(identity), KEY, UUID(int=1)
    ) == [record]
    with pytest.raises(ValueError, match="anchor missing"):
        load_current_records(Reader(), "bucket", str(identity), KEY, UUID(int=2))
    with pytest.raises(ValueError, match="authentication"):
        load_current_records(
            Reader(), "bucket", str(identity), b"wrong" * 8, UUID(int=1)
        )
