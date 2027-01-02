"""Exercise domain decisions without a database or Django model instances."""

from dataclasses import replace

import pytest

from core.domain import (
    CandidateFacts,
    EditSupersessionDecision,
    EditVisibilityDecision,
    OperationRefused,
    decide_edit_supersession,
    decide_edit_visibility,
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


@pytest.mark.parametrize(
    ("baseline_id", "baseline_age", "edit_age", "hiding", "requested", "expected"),
    [
        (
            7,
            "16-or-over",
            "16-or-over",
            None,
            False,
            EditVisibilityDecision(None, "published", None),
        ),
        (
            7,
            "16-or-over",
            "under-16",
            None,
            False,
            EditVisibilityDecision(7, "awaiting-edit", None),
        ),
        (
            7,
            "16-or-over",
            "16-or-over",
            "manual",
            True,
            EditVisibilityDecision(7, "published", "manual"),
        ),
        (
            7,
            "16-or-over",
            "16-or-over",
            None,
            True,
            EditVisibilityDecision(7, "published", "until-approved"),
        ),
    ],
)
def test_edit_visibility_spec_examples(
    baseline_id: int,
    baseline_age: str,
    edit_age: str,
    hiding: str | None,
    requested: bool,
    expected: EditVisibilityDecision,
) -> None:
    assert (
        decide_edit_visibility(
            baseline_id=baseline_id,
            baseline_age_band=baseline_age,
            proposed_age_band=edit_age,
            testimony_state="published",
            contributor_hiding=hiding,
            hide_until_approved=requested,
        )
        == expected
    )


def test_edit_visibility_no_baseline_preserves_existing_behavior() -> None:
    assert decide_edit_visibility(
        baseline_id=None,
        baseline_age_band=None,
        proposed_age_band="16-or-over",
        testimony_state="submitted",
        contributor_hiding=None,
        hide_until_approved=True,
    ) == EditVisibilityDecision(None, "submitted", "until-approved")


@pytest.mark.parametrize(
    ("baseline", "old_request", "age", "standing", "expected"),
    [
        (5, None, "16-or-over", False, EditSupersessionDecision(None, None, False)),
        (5, 9, "under-16", False, EditSupersessionDecision(9, 6, True)),
        (5, 9, "under-16", True, EditSupersessionDecision(9, 6, False)),
        (5, 9, "16-or-over", False, EditSupersessionDecision(9, 6, False)),
    ],
)
def test_edit_supersession_decisions(
    baseline: int,
    old_request: int | None,
    age: str,
    standing: bool,
    expected: EditSupersessionDecision,
) -> None:
    current = 5 if old_request is None else 6
    assert (
        decide_edit_supersession(
            current_revision_id=current,
            baseline_revision_id=baseline,
            old_request_id=old_request,
            proposed_age_band=age,
            standing_authorization=standing,
        )
        == expected
    )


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
