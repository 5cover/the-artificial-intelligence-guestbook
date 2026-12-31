import json
from dataclasses import replace
from uuid import UUID

import pytest

from recovery_service.state import (
    ErasedTarget,
    JournalState,
    RecoveryTarget,
    Restriction,
    decode_state,
    encode_state,
)


def test_full_state_round_trip_and_reservations_preserve_unrelated_state() -> None:
    state = JournalState(
        version=2,
        predecessor_digest="a" * 64,
        erased_targets=(
            ErasedTarget(
                UUID(int=1),
                RecoveryTarget(
                    "account",
                    testimony_id=7,
                    revision_id=9,
                    account_id=4,
                    request_id=10,
                    public_id=20,
                ),
                "2026-12-30T12:00:00+00:00",
            ),
        ),
        restrictions=(
            Restriction(
                UUID(int=2),
                "hold",
                RecoveryTarget(
                    "testimony",
                    testimony_id=7,
                    revision_id=9,
                    request_id=10,
                    edition_ids=("2026.1",),
                ),
            ),
            Restriction(
                UUID(int=3),
                "hold",
                RecoveryTarget(
                    "testimony",
                    testimony_id=7,
                    revision_id=9,
                    request_id=11,
                    edition_ids=("2026.2",),
                ),
            ),
            Restriction(
                UUID(int=4),
                "withdrawal",
                RecoveryTarget(
                    "account",
                    testimony_id=7,
                    revision_id=9,
                    account_id=4,
                    request_id=10,
                ),
            ),
            Restriction(
                UUID(int=5),
                "hide",
                RecoveryTarget(
                    "parental-editions-only",
                    testimony_id=7,
                    request_id=12,
                    edition_ids=("2026.3",),
                ),
            ),
        ),
        public_id_high_water=20,
        revision_floors=((7, 3), (8, 10)),
    )
    assert decode_state(encode_state(state)) == state
    updated = state.reserve_public_id(25).reserve_revision(7, 5)
    assert updated == replace(
        state, public_id_high_water=25, revision_floors=((7, 5), (8, 10))
    )
    assert decode_state(encode_state(updated)) == updated
    assert b"content" not in encode_state(updated)


def test_allocation_floors_never_fall_and_are_independent() -> None:
    state = (
        JournalState(1, None)
        .reserve_public_id(8)
        .reserve_revision(1, 4)
        .reserve_revision(2, 9)
    )
    updated = state.reserve_public_id(3).reserve_revision(1, 2).reserve_revision(2, 10)
    assert updated.public_id_high_water == 8
    assert updated.revision_floors == ((1, 4), (2, 10))


def test_successor_preserves_and_adds_metadata_and_floors() -> None:
    target = RecoveryTarget("testimony", testimony_id=1, revision_id=2)
    erased = ErasedTarget(UUID(int=1), target)
    restriction = Restriction(UUID(int=2), "hold", target)
    state = JournalState(3, "a" * 64, (erased,), (restriction,), 9, ((1, 8), (2, 4)))
    extra_erasure = ErasedTarget(UUID(int=3), target)
    extra_restriction = Restriction(UUID(int=4), "hide", target)

    unchanged = state.successor("b" * 64)
    assert unchanged == replace(state, version=4, predecessor_digest="b" * 64)
    updated = state.successor(
        "c" * 64,
        erased_targets=(extra_erasure,),
        restrictions=(extra_restriction,),
        public_id_high_water=3,
        revision_floors=((1, 1), (3, 5)),
    )
    assert updated.version == 4
    assert updated.predecessor_digest == "c" * 64
    assert updated.erased_targets == (erased, extra_erasure)
    assert updated.restrictions == (restriction, extra_restriction)
    assert updated.public_id_high_water == 9
    assert updated.revision_floors == ((1, 8), (2, 4), (3, 5))
    raised = updated.successor(
        "d" * 64, public_id_high_water=12, revision_floors=((1, 10),)
    )
    assert raised.public_id_high_water == 12
    assert raised.revision_floors == ((1, 10), (2, 4), (3, 5))
    assert decode_state(encode_state(raised)) == raised


def test_successor_rejects_reused_operation_ids_and_invalid_digest() -> None:
    target = RecoveryTarget("testimony", testimony_id=1, revision_id=2)
    erased = ErasedTarget(UUID(int=1), target)
    restriction = Restriction(UUID(int=2), "hold", target)
    state = JournalState(1, None, (erased,), (restriction,))
    for additions in (
        {"erased_targets": (erased,)},
        {"restrictions": (replace(restriction, operation_id=erased.operation_id),)},
        {"erased_targets": (replace(erased, operation_id=restriction.operation_id),)},
        {
            "erased_targets": (replace(erased, operation_id=UUID(int=3)),),
            "restrictions": (replace(restriction, operation_id=UUID(int=3)),),
        },
    ):
        with pytest.raises(ValueError, match="conflicting"):
            state.successor("a" * 64, **additions)
    with pytest.raises(ValueError, match="predecessor digest"):
        state.successor("invalid")


@pytest.mark.parametrize(
    "change",
    [
        {"version": True},
        {"version": 2},
        {"predecessor_digest": "a" * 64},
        {"public_id_high_water": -1},
        {"revision_floors": [[1, 2], [1, 3]]},
        {"revision_floors": [[1, True]]},
        {"erased_targets": [["testimony", 2]]},
        {"restrictions": [["unknown", 1]]},
        {"arbitrary_content": "erased text"},
    ],
)
def test_rejects_malformed_state(change: dict[str, object]) -> None:
    raw = json.loads(encode_state(JournalState(1, None)))
    raw.update(change)
    with pytest.raises(ValueError):
        decode_state(json.dumps(raw).encode())


def test_rejects_duplicate_json_fields() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        decode_state(b'{"version":1,"version":1}')


def test_rejects_unsupported_scope_and_duplicate_operation_identity() -> None:
    with pytest.raises(ValueError, match="scope"):
        RecoveryTarget("secret-purge", testimony_id=1)  # type: ignore[arg-type]
    target = RecoveryTarget("testimony", testimony_id=1, revision_id=2)
    one = Restriction(UUID(int=1), "hold", target)
    two = Restriction(UUID(int=1), "hide", target)
    with pytest.raises(ValueError, match="duplicate"):
        JournalState(1, None, restrictions=(one, two))


def test_removing_one_independent_protection_keeps_the_other() -> None:
    target = RecoveryTarget("testimony", testimony_id=1, revision_id=2)
    one = Restriction(UUID(int=1), "hold", replace(target, request_id=3))
    two = Restriction(UUID(int=2), "hold", replace(target, request_id=4))
    state = JournalState(1, None, restrictions=(one, two))
    assert decode_state(encode_state(state)).restrictions == (one, two)
    assert replace(state, restrictions=(two,)).restrictions == (two,)


def test_decoder_rejects_unsupported_scope_and_extra_target_data() -> None:
    target = RecoveryTarget("testimony", testimony_id=1, revision_id=2)
    state = JournalState(
        1, None, restrictions=(Restriction(UUID(int=1), "hold", target),)
    )
    raw = json.loads(encode_state(state))
    raw["restrictions"][0]["target"]["scope"] = "secret-purge"
    with pytest.raises(ValueError, match="scope"):
        decode_state(json.dumps(raw).encode())
    raw = json.loads(encode_state(state))
    raw["restrictions"][0]["target"]["content"] = "erased text"
    with pytest.raises(ValueError, match="shape"):
        decode_state(json.dumps(raw).encode())
