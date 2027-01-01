"""Age-encrypted append-only recovery evidence in S3-compatible storage.

This is a storage primitive, not a restore verifier. In particular, successfully
reading some objects cannot establish that the current journal is complete.
"""

from __future__ import annotations

import hmac
import json
import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Literal, Protocol, cast
from uuid import UUID, uuid4

import pyrage  # type: ignore[import-untyped]


class ObjectWriter(Protocol):
    """The subset of a configured S3 client needed to upload one object."""

    def put_object(self, **kwargs: object) -> dict[str, object]: ...

    def get_object_retention(self, **kwargs: object) -> dict[str, object]: ...


@dataclass(frozen=True)
class RecoveryRecord:
    """Content-free evidence of one exact recovery operation or decision.

    The caller allocates operation_id once and reuses it on retry. The ordering
    value is allocated under the same lock as the affected domain operation.
    `revision_id` identifies the exact affected revision, not the current one
    at replay time. No free-text payload is accepted by this representation.
    A prepared record is not evidence that the database action committed.
    """

    operation_id: UUID
    kind: Literal["reservation", "restriction", "erasure"]
    stage: Literal["prepared", "committed"]
    order: int
    testimony_id: int | None
    revision_id: int | None = None
    account_id: int | None = None
    public_id: int | None = None
    revision_number: int | None = None
    scope: Literal[
        "testimony", "account", "parental-editions-only", "never-published"
    ] = "testimony"
    request_id: int | None = None
    edition_ids: tuple[str, ...] = ()
    effective_at: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.operation_id, UUID):
            raise ValueError("operation ID must be a UUID")
        if type(self.order) is not int:
            raise ValueError("ordering position is required")
        if self.scope not in {
            "testimony",
            "account",
            "parental-editions-only",
            "never-published",
        }:
            raise ValueError("unsupported recovery scope")
        if self.scope == "never-published" and (
            self.kind != "erasure"
            or self.testimony_id is None
            or self.revision_id is None
            or self.account_id is None
            or self.public_id is not None
            or self.revision_number is not None
            or self.request_id is not None
            or self.edition_ids
            or self.effective_at is None
        ):
            raise ValueError("never-published erasure requires an exact private target")
        if self.scope == "testimony" and self.testimony_id is None:
            raise ValueError("testimony scope requires a testimony")
        if self.scope == "account" and self.account_id is None:
            raise ValueError("account scope requires an account")
        if self.scope == "parental-editions-only" and (
            self.testimony_id is None or self.request_id is None
        ):
            raise ValueError(
                "parental edition restriction requires exact request and testimony"
            )
        if (
            not isinstance(self.edition_ids, tuple)
            or any(
                not isinstance(value, str)
                or re.fullmatch(r"[0-9]{4}\.(0|[1-9][0-9]*)", value) is None
                for value in self.edition_ids
            )
            or len(set(self.edition_ids)) != len(self.edition_ids)
        ):
            raise ValueError("invalid or duplicate edition IDs")
        if self.kind not in {"reservation", "restriction", "erasure"}:
            raise ValueError("unsupported recovery record kind")
        if self.stage not in {"prepared", "committed"}:
            raise ValueError("unsupported recovery stage")
        for value in (
            self.order,
            self.testimony_id,
            self.revision_id,
            self.account_id,
            self.public_id,
            self.revision_number,
            self.request_id,
        ):
            if value is not None and (type(value) is not int or value < 1):
                raise ValueError(
                    "recovery identifiers and order must be positive integers"
                )
        if self.kind == "reservation" and (
            (self.public_id is None and self.revision_number is None)
            or self.revision_id is None
            or self.testimony_id is None
        ):
            raise ValueError(
                "reservation requires a public or revision number and exact target"
            )
        if (
            self.kind == "restriction"
            and self.scope == "account"
            and (
                self.request_id is None
                or (self.testimony_id is not None and self.revision_id is None)
            )
        ):
            raise ValueError(
                "account restriction requires exact request and revision if applicable"
            )
        if (
            self.kind == "restriction"
            and self.scope == "testimony"
            and (self.revision_id is None or self.testimony_id is None)
        ):
            raise ValueError("restriction requires an exact revision identifier")
        if self.effective_at is not None:
            instant = datetime.fromisoformat(self.effective_at)
            if instant.tzinfo is None or instant.utcoffset() is None:
                raise ValueError("recovery timestamp requires a timezone")


def append_record(
    client: ObjectWriter,
    bucket: str,
    recipient: str,
    record: RecoveryRecord,
    now: datetime,
    authentication_key: bytes,
) -> ObjectReceipt:
    """Encrypt and append one record, returning its independently stored key.

    Each attempt uses a new random key. This avoids conditional overwrites,
    which Hetzner does not support for versioned buckets. A timeout is
    ambiguous: callers must retain the operation ID and reconcile every copy,
    not assume the instruction was absent. Only a response containing a
    version ID is acknowledged. Object lock requires a configured versioned,
    lock-enabled bucket; provider semantics and independent access remain
    deployment prerequisites and require an actual recovery drill.
    """
    if not bucket or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("a bucket and timezone-aware time are required")
    if len(authentication_key) < 32:
        raise ValueError("journal authentication key must be at least 32 bytes")
    payload = asdict(record)
    payload["operation_id"] = str(record.operation_id)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    tag = hmac.digest(authentication_key, canonical, "sha256").hex()
    encoded = json.dumps(
        {"record": payload, "tag": tag}, sort_keys=True, separators=(",", ":")
    ).encode()
    parsed_recipient = pyrage.x25519.Recipient.from_str(recipient)
    encrypted = cast(bytes, pyrage.encrypt(encoded, [parsed_recipient]))
    key = f"journal/v1/{uuid4()}.age"
    retain_until = (now.astimezone(UTC) + timedelta(days=31)).replace(microsecond=0)
    response = client.put_object(
        Bucket=bucket,
        Key=key,
        Body=encrypted,
        ContentType="application/octet-stream",
        ChecksumAlgorithm="SHA256",
        ObjectLockMode="COMPLIANCE",
        ObjectLockRetainUntilDate=retain_until,
    )
    if not isinstance(response.get("VersionId"), str) or not response["VersionId"]:
        raise RuntimeError("journal upload did not confirm a versioned object")
    version_id = cast(str, response["VersionId"])
    retention = client.get_object_retention(
        Bucket=bucket, Key=key, VersionId=version_id
    ).get("Retention")
    if not isinstance(retention, dict) or retention.get("Mode") != "COMPLIANCE":
        raise RuntimeError("journal object retention was not confirmed")
    expires = retention.get("RetainUntilDate")
    if (
        not isinstance(expires, datetime)
        or expires.tzinfo is None
        or expires < retain_until
    ):
        raise RuntimeError("journal object retention expires too soon")
    return ObjectReceipt(key, version_id, sha256(encrypted).hexdigest())


class ObjectReader(Protocol):
    """The subset of an S3 client needed to retrieve an exact object version."""

    def get_object(self, **kwargs: object) -> dict[str, object]: ...


class ObjectBody(Protocol):
    def read(self, amount: int) -> bytes: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class ObjectReceipt:
    """An exact stored object and its ciphertext digest, independently witnessed."""

    key: str
    version_id: str
    sha256: str


def load_record(
    client: ObjectReader,
    bucket: str,
    receipt: ObjectReceipt,
    identity: str,
    authentication_key: bytes,
) -> RecoveryRecord:
    """Fetch and decrypt the exact version named by a trusted receipt.

    This checks corruption, shared-key authentication and schema, not inventory currency.
    A caller must obtain the receipt from a separately trusted current inventory;
    fetching only objects discoverable in the bucket cannot prove completeness.
    Any missing, changed, malformed or undecryptable object raises an exception.
    """
    if (
        not receipt.key.startswith("journal/v1/")
        or not receipt.version_id
        or len(receipt.sha256) != 64
    ):
        raise ValueError("invalid object receipt")
    response = client.get_object(
        Bucket=bucket, Key=receipt.key, VersionId=receipt.version_id
    )
    body = cast(ObjectBody, response["Body"])
    try:
        ciphertext = body.read(65537)
    finally:
        body.close()
    if len(ciphertext) > 65536 or sha256(ciphertext).hexdigest() != receipt.sha256:
        raise ValueError("journal object digest or size mismatch")
    private_identity = pyrage.x25519.Identity.from_str(identity)
    plaintext = cast(bytes, pyrage.decrypt(ciphertext, [private_identity]))
    if len(authentication_key) < 32:
        raise ValueError("journal authentication key must be at least 32 bytes")
    envelope: object = json.loads(plaintext)
    if not isinstance(envelope, dict) or set(envelope) != {"record", "tag"}:
        raise ValueError("invalid recovery envelope")
    raw: object = envelope["record"]
    tag: object = envelope["tag"]
    canonical = json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()
    if not isinstance(tag, str) or not hmac.compare_digest(
        tag, hmac.digest(authentication_key, canonical, "sha256").hex()
    ):
        raise ValueError("invalid recovery authentication")
    expected_fields = {
        "operation_id",
        "kind",
        "stage",
        "order",
        "testimony_id",
        "revision_id",
        "account_id",
        "public_id",
        "revision_number",
        "scope",
        "request_id",
        "edition_ids",
        "effective_at",
    }
    if not isinstance(raw, dict) or set(raw) not in (
        expected_fields,
        expected_fields - {"effective_at"},
    ):
        raise ValueError("invalid recovery record shape")
    try:
        return RecoveryRecord(
            operation_id=UUID(raw["operation_id"]),
            kind=raw["kind"],
            stage=raw["stage"],
            order=raw["order"],
            testimony_id=raw["testimony_id"],
            revision_id=raw["revision_id"],
            account_id=raw["account_id"],
            public_id=raw["public_id"],
            revision_number=raw["revision_number"],
            scope=raw["scope"],
            request_id=raw["request_id"],
            edition_ids=tuple(raw["edition_ids"]),
            effective_at=raw.get("effective_at"),
        )
    except (TypeError, KeyError, AttributeError) as exc:
        raise ValueError("invalid recovery record values") from exc


def reconcile_records(records: list[RecoveryRecord]) -> list[RecoveryRecord]:
    """Deduplicate retry evidence and reject ambiguous or conflicting operations.

    Inputs must already cover the independently verified current inventory.
    A restriction or erasure with only a preparation blocks automated replay.
    Reservations are retained even if their database transaction rolled back.
    Two operations cannot have the same ordering position. This function does
    not apply database mutations or establish the inventory's authenticity.
    """
    from dataclasses import replace

    operations: dict[UUID, dict[str, RecoveryRecord]] = {}
    positions: dict[int, UUID] = {}
    for record in records:
        previous_operation = positions.setdefault(record.order, record.operation_id)
        if previous_operation != record.operation_id:
            raise ValueError("recovery ordering collision")
        stages = operations.setdefault(record.operation_id, {})
        prior = stages.setdefault(record.stage, record)
        if prior != record:
            raise ValueError("conflicting recovery evidence")
    result: list[RecoveryRecord] = []
    for stages in operations.values():
        prepared = stages.get("prepared")
        committed = stages.get("committed")
        if prepared is None:
            raise ValueError("commit without preparation")
        if committed is not None and replace(committed, stage="prepared") != prepared:
            raise ValueError("commit target differs from preparation")
        if prepared.kind != "reservation" and committed is None:
            raise ValueError("ambiguous recovery operation")
        result.append(committed if committed is not None else prepared)
    return sorted(result, key=lambda record: record.order)


class VersionReader(ObjectReader, Protocol):
    """Version listing and retention operations required for isolated restore."""

    def list_object_versions(self, **kwargs: object) -> dict[str, object]: ...

    def get_object_retention(self, **kwargs: object) -> dict[str, object]: ...


def load_current_records(
    client: VersionReader,
    bucket: str,
    identity: str,
    authentication_key: bytes,
    required_anchor: UUID,
) -> list[RecoveryRecord]:
    """Read all retained versions and require an independently known anchor.

    This trusts the provider to return every current version. A missing anchor,
    malformed listing, failed retention check, corrupt object or authentication
    failure stops recovery. Delete markers do not suppress older locked versions.
    An anchor detects a missing known record, not omission of an unknown newer
    record. The custodian must verify provider listing and retained access in a
    real restore drill before treating this as the current inventory.
    """
    records: list[RecoveryRecord] = []
    arguments: dict[str, object] = {"Bucket": bucket, "Prefix": "journal/v1/"}
    seen: set[tuple[str, str]] = set()
    seen_markers: set[tuple[str, str]] = set()
    while True:
        page = client.list_object_versions(**arguments)
        versions = page.get("Versions", [])
        if not isinstance(versions, list):
            raise ValueError("invalid journal version listing")
        for item in versions:
            if not isinstance(item, dict):
                raise ValueError("invalid journal version")
            key = item.get("Key")
            version = item.get("VersionId")
            modified = item.get("LastModified")
            if (
                not isinstance(key, str)
                or not key.startswith("journal/v1/")
                or not isinstance(version, str)
                or not version
                or not isinstance(modified, datetime)
                or modified.tzinfo is None
                or (key, version) in seen
            ):
                raise ValueError("invalid or duplicate journal version")
            seen.add((key, version))
            retention = client.get_object_retention(
                Bucket=bucket, Key=key, VersionId=version
            ).get("Retention")
            if not isinstance(retention, dict) or retention.get("Mode") != "COMPLIANCE":
                raise ValueError("journal version has no compliance retention")
            expiry = retention.get("RetainUntilDate")
            if (
                not isinstance(expiry, datetime)
                or expiry.tzinfo is None
                or expiry < modified + timedelta(days=30)
            ):
                raise ValueError("journal version has insufficient retention")
            response = client.get_object(Bucket=bucket, Key=key, VersionId=version)
            body = cast(ObjectBody, response["Body"])
            try:
                ciphertext = body.read(65537)
            finally:
                body.close()
            if len(ciphertext) > 65536:
                raise ValueError("journal object exceeds size limit")
            receipt = ObjectReceipt(key, version, sha256(ciphertext).hexdigest())
            records.append(
                load_record(client, bucket, receipt, identity, authentication_key)
            )
        truncated = page.get("IsTruncated")
        if truncated is False:
            break
        if truncated is not True:
            raise ValueError("journal listing omitted pagination state")
        next_key = page.get("NextKeyMarker")
        next_version = page.get("NextVersionIdMarker")
        if not isinstance(next_key, str) or not isinstance(next_version, str):
            raise ValueError("journal listing omitted continuation")
        marker = (next_key, next_version)
        if marker in seen_markers:
            raise ValueError("journal listing did not advance")
        seen_markers.add(marker)
        arguments["KeyMarker"] = next_key
        arguments["VersionIdMarker"] = next_version
    if not any(record.operation_id == required_anchor for record in records):
        raise ValueError("required journal anchor missing")
    return records
