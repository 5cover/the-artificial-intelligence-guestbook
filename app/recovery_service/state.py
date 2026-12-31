"""Partial journal state values; not suitable for storage, replay or cutover.

Required erasure scopes are not yet represented. This module does not establish
authentication, chain integrity, a current head or post-commit removal ordering.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from typing import Literal
from uuid import UUID

Scope = Literal["testimony", "account", "parental-editions-only"]
RestrictionKind = Literal["hide", "hold", "withdrawal", "privacy-correction"]
_RESTRICTION_KINDS = {"hide", "hold", "withdrawal", "privacy-correction"}


def _positive(value: object) -> bool:
    return type(value) is int and value > 0


@dataclass(frozen=True)
class RecoveryTarget:
    """Existing exact recovery targets, without testimony or case contents.

    Field-level corrections, secret purges and closed illegal-content file
    deletion are not yet representable by this value.
    """

    scope: Scope
    testimony_id: int | None = None
    revision_id: int | None = None
    account_id: int | None = None
    request_id: int | None = None
    public_id: int | None = None
    edition_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.scope not in {"testimony", "account", "parental-editions-only"}:
            raise ValueError("unsupported recovery scope")
        if any(
            value is not None and not _positive(value)
            for value in (
                self.testimony_id,
                self.revision_id,
                self.account_id,
                self.request_id,
                self.public_id,
            )
        ):
            raise ValueError("invalid target identifier")
        if self.scope == "testimony" and self.testimony_id is None:
            raise ValueError("testimony scope requires testimony")
        if self.scope == "account" and self.account_id is None:
            raise ValueError("account scope requires account")
        if self.scope == "parental-editions-only" and (
            self.testimony_id is None or self.request_id is None
        ):
            raise ValueError("parental scope requires testimony and request")
        if (
            not isinstance(self.edition_ids, tuple)
            or any(
                not isinstance(value, str)
                or re.fullmatch(r"[0-9]{4}\.(0|[1-9][0-9]*)", value) is None
                for value in self.edition_ids
            )
            or len(set(self.edition_ids)) != len(self.edition_ids)
        ):
            raise ValueError("invalid edition identifiers")
        object.__setattr__(self, "edition_ids", tuple(sorted(self.edition_ids)))


@dataclass(frozen=True)
class ErasedTarget:
    operation_id: UUID
    target: RecoveryTarget
    effective_at: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.operation_id, UUID) or not isinstance(
            self.target, RecoveryTarget
        ):
            raise ValueError("invalid erasure")
        if self.target.scope not in {"testimony", "account"} or self.target.edition_ids:
            raise ValueError("unsupported erasure scope")
        if self.effective_at is not None:
            if not isinstance(self.effective_at, str):
                raise ValueError("invalid erasure timestamp")
            instant = datetime.fromisoformat(self.effective_at)
            if instant.tzinfo is None or instant.utcoffset() is None:
                raise ValueError("erasure timestamp requires a timezone")


@dataclass(frozen=True)
class Restriction:
    operation_id: UUID
    kind: RestrictionKind
    target: RecoveryTarget

    def __post_init__(self) -> None:
        if (
            not isinstance(self.operation_id, UUID)
            or not isinstance(self.target, RecoveryTarget)
            or self.kind not in _RESTRICTION_KINDS
        ):
            raise ValueError("invalid restriction")
        if self.target.scope == "testimony" and self.target.revision_id is None:
            raise ValueError("testimony restriction requires exact revision")
        if self.target.scope == "account" and (
            self.target.request_id is None
            or (
                self.target.testimony_id is not None and self.target.revision_id is None
            )
        ):
            raise ValueError("account restriction requires exact request and revision")


@dataclass(frozen=True)
class JournalState:
    version: int
    predecessor_digest: str | None
    erased_targets: tuple[ErasedTarget, ...] = ()
    restrictions: tuple[Restriction, ...] = ()
    public_id_high_water: int = 0
    revision_floors: tuple[tuple[int, int], ...] = ()

    def __post_init__(self) -> None:
        if not _positive(self.version):
            raise ValueError("invalid journal version")
        if self.version == 1:
            if self.predecessor_digest is not None:
                raise ValueError("first version has no predecessor")
        elif (
            not isinstance(self.predecessor_digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", self.predecessor_digest) is None
        ):
            raise ValueError("invalid predecessor digest")
        if (
            not isinstance(self.erased_targets, tuple)
            or any(not isinstance(item, ErasedTarget) for item in self.erased_targets)
            or len(set(self.erased_targets)) != len(self.erased_targets)
            or not isinstance(self.restrictions, tuple)
            or any(not isinstance(item, Restriction) for item in self.restrictions)
            or len(set(self.restrictions)) != len(self.restrictions)
            or len({item.operation_id for item in self.erased_targets})
            != len(self.erased_targets)
            or len({item.operation_id for item in self.restrictions})
            != len(self.restrictions)
        ):
            raise ValueError("invalid or duplicate journal targets")
        if type(self.public_id_high_water) is not int or self.public_id_high_water < 0:
            raise ValueError("invalid public ID high-water mark")
        if not isinstance(self.revision_floors, tuple) or any(
            not isinstance(item, tuple)
            or len(item) != 2
            or not _positive(item[0])
            or not _positive(item[1])
            for item in self.revision_floors
        ):
            raise ValueError("invalid revision floors")
        if len({item[0] for item in self.revision_floors}) != len(self.revision_floors):
            raise ValueError("duplicate testimony revision floor")
        object.__setattr__(
            self,
            "erased_targets",
            tuple(sorted(self.erased_targets, key=lambda x: x.operation_id)),
        )
        object.__setattr__(
            self,
            "restrictions",
            tuple(sorted(self.restrictions, key=lambda x: x.operation_id)),
        )
        object.__setattr__(self, "revision_floors", tuple(sorted(self.revision_floors)))

    def reserve_public_id(self, number: int) -> JournalState:
        if not _positive(number):
            raise ValueError("invalid public ID")
        return replace(
            self, public_id_high_water=max(self.public_id_high_water, number)
        )

    def reserve_revision(self, testimony_id: int, number: int) -> JournalState:
        if not _positive(testimony_id) or not _positive(number):
            raise ValueError("invalid revision reservation")
        floors = dict(self.revision_floors)
        floors[testimony_id] = max(floors.get(testimony_id, 0), number)
        return replace(self, revision_floors=tuple(sorted(floors.items())))

    def successor(
        self,
        predecessor_digest: str,
        *,
        erased_targets: tuple[ErasedTarget, ...] = (),
        restrictions: tuple[Restriction, ...] = (),
        public_id_high_water: int | None = None,
        revision_floors: tuple[tuple[int, int], ...] = (),
    ) -> JournalState:
        """Add metadata to a successor; the caller must verify the supplied digest."""
        additions = JournalState(
            1,
            None,
            erased_targets=erased_targets,
            restrictions=restrictions,
            revision_floors=revision_floors,
        )
        existing_ids = {item.operation_id for item in self.erased_targets} | {
            item.operation_id for item in self.restrictions
        }
        added_ids = [item.operation_id for item in additions.erased_targets] + [
            item.operation_id for item in additions.restrictions
        ]
        if len(set(added_ids)) != len(added_ids) or existing_ids.intersection(
            added_ids
        ):
            raise ValueError("conflicting journal operation ID")
        state = replace(
            self,
            version=self.version + 1,
            predecessor_digest=predecessor_digest,
            erased_targets=self.erased_targets + additions.erased_targets,
            restrictions=self.restrictions + additions.restrictions,
        )
        if public_id_high_water is not None:
            state = state.reserve_public_id(public_id_high_water)
        for testimony_id, floor in additions.revision_floors:
            state = state.reserve_revision(testimony_id, floor)
        return state


def encode_state(state: JournalState) -> bytes:
    """Encode only the fixed recovery metadata fields, without encryption."""
    return json.dumps(
        {
            "version": state.version,
            "predecessor_digest": state.predecessor_digest,
            "erased_targets": [
                {
                    "operation_id": str(x.operation_id),
                    "target": asdict(x.target),
                    "effective_at": x.effective_at,
                }
                for x in state.erased_targets
            ],
            "restrictions": [
                {
                    "operation_id": str(x.operation_id),
                    "kind": x.kind,
                    "target": asdict(x.target),
                }
                for x in state.restrictions
            ],
            "public_id_high_water": state.public_id_high_water,
            "revision_floors": [list(x) for x in sorted(state.revision_floors)],
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate journal field")
        result[key] = value
    return result


def decode_state(data: bytes) -> JournalState:
    """Validate the entire metadata shape; this does not authenticate a journal."""
    try:
        raw: object = json.loads(data, object_pairs_hook=_unique_object)
        if not isinstance(raw, dict) or set(raw) != {
            "version",
            "predecessor_digest",
            "erased_targets",
            "restrictions",
            "public_id_high_water",
            "revision_floors",
        }:
            raise ValueError("invalid journal state shape")
        erased = raw["erased_targets"]
        restrictions = raw["restrictions"]
        floors = raw["revision_floors"]
        if any(not isinstance(items, list) for items in (erased, restrictions, floors)):
            raise ValueError("invalid journal state lists")
        if any(
            not isinstance(item, list) or len(item) != 2
            for items in (floors,)
            for item in items
        ):
            raise ValueError("invalid journal state entry")
        return JournalState(
            version=raw["version"],
            predecessor_digest=raw["predecessor_digest"],
            erased_targets=tuple(_decode_erasure(item) for item in erased),
            restrictions=tuple(_decode_restriction(item) for item in restrictions),
            public_id_high_water=raw["public_id_high_water"],
            revision_floors=tuple((item[0], item[1]) for item in floors),
        )
    except (TypeError, AttributeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid journal state") from exc


def _decode_target(raw: object) -> RecoveryTarget:
    if (
        not isinstance(raw, dict)
        or set(raw)
        != {
            "scope",
            "testimony_id",
            "revision_id",
            "account_id",
            "request_id",
            "public_id",
            "edition_ids",
        }
        or not isinstance(raw["edition_ids"], list)
    ):
        raise ValueError("invalid recovery target shape")
    return RecoveryTarget(**{**raw, "edition_ids": tuple(raw["edition_ids"])})


def _decode_erasure(raw: object) -> ErasedTarget:
    if not isinstance(raw, dict) or set(raw) != {
        "operation_id",
        "target",
        "effective_at",
    }:
        raise ValueError("invalid erasure shape")
    return ErasedTarget(
        UUID(raw["operation_id"]), _decode_target(raw["target"]), raw["effective_at"]
    )


def _decode_restriction(raw: object) -> Restriction:
    if not isinstance(raw, dict) or set(raw) != {"operation_id", "kind", "target"}:
        raise ValueError("invalid restriction shape")
    return Restriction(
        UUID(raw["operation_id"]), raw["kind"], _decode_target(raw["target"])
    )
