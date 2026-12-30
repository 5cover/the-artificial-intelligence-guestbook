"""Exercise domain decisions without a database or Django model instances."""

from dataclasses import replace

import pytest

from core.domain import (
    CandidateFacts,
    OperationRefused,
    decide_installation,
    require_current_candidate,
)


def test_exact_candidate_and_protective_blocks() -> None:
    valid = CandidateFacts(
        selected_revision=2,
        latest_revision=2,
        revision_state="pending",
        withdrawal_blocked=False,
        legal_hold=False,
        testimony_state="published",
        scheduled_decision=False,
    )
    require_current_candidate(valid)
    for facts in (
        replace(valid, latest_revision=3),
        replace(valid, revision_state="returned"),
        replace(valid, withdrawal_blocked=True),
        replace(valid, legal_hold=True),
        replace(valid, testimony_state="withdrawn"),
        replace(valid, scheduled_decision=True),
    ):
        with pytest.raises(OperationRefused):
            require_current_candidate(facts)


def test_approval_and_parent_authority_are_both_required() -> None:
    def decide(
        state: str, parent: bool, standing: bool, hiding: str | None
    ) -> tuple[bool, bool, bool]:
        result = decide_installation(
            revision_state=state,
            age_band="under-16",
            parental_confirmation=parent,
            standing_authorization=standing,
            contributor_hiding=hiding,
        )
        return result.install, result.expose, result.clear_temporary_hide

    assert decide("approved", False, False, "until-approved") == (False, False, False)
    assert decide("approved", True, False, "until-approved") == (True, True, True)
    assert decide("approved", False, True, "manual") == (True, False, False)
    assert decide("pending", True, False, "until-approved") == (False, False, False)
