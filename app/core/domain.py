"""Framework-independent decisions for candidate review and publication."""

from dataclasses import dataclass


class OperationRefused(Exception):
    """The requested transition is not permitted for the current facts."""


@dataclass(frozen=True)
class EditSupersessionDecision:
    delete_request_id: int | None
    clear_revision_id: int | None
    needs_parental_request: bool


def decide_edit_supersession(
    *,
    current_revision_id: int,
    baseline_revision_id: int | None,
    old_request_id: int | None,
    proposed_age_band: str,
    standing_authorization: bool,
) -> EditSupersessionDecision:
    """Decide which old candidate facts to retire and whether to request consent."""
    return EditSupersessionDecision(
        delete_request_id=old_request_id,
        clear_revision_id=(
            current_revision_id if current_revision_id != baseline_revision_id else None
        ),
        needs_parental_request=(
            proposed_age_band == "under-16" and not standing_authorization
        ),
    )


@dataclass(frozen=True)
class EditVisibilityDecision:
    prepare_hide_revision_id: int | None
    testimony_state: str
    contributor_hiding: str | None


def decide_edit_visibility(
    *,
    baseline_id: int | None,
    baseline_age_band: str | None,
    proposed_age_band: str,
    testimony_state: str,
    contributor_hiding: str | None,
    hide_until_approved: bool,
) -> EditVisibilityDecision:
    """Decide protection and visibility changes for a new edit."""
    conflicting = (
        baseline_id is not None
        and baseline_age_band == "16-or-over"
        and proposed_age_band == "under-16"
    )
    return EditVisibilityDecision(
        prepare_hide_revision_id=(
            baseline_id if conflicting or hide_until_approved else None
        ),
        testimony_state="awaiting-edit" if conflicting else testimony_state,
        contributor_hiding=(
            "until-approved"
            if hide_until_approved and contributor_hiding != "manual"
            else contributor_hiding
        ),
    )


@dataclass(frozen=True)
class CandidateFacts:
    """Facts reloaded under the testimony lock by the persistence adapter."""

    selected_revision: int
    latest_revision: int | None
    revision_state: str | None
    withdrawal_blocked: bool
    legal_hold: bool
    testimony_state: str
    scheduled_decision: bool


def require_current_candidate(facts: CandidateFacts) -> None:
    """Refuse stale or blocked work before any candidate decision is made.

    Correctness under concurrent writers depends on the caller holding the
    testimony lock while loading these facts and applying the resulting change.
    """
    if facts.latest_revision != facts.selected_revision or facts.revision_state not in {
        "pending",
        "approved",
    }:
        raise OperationRefused("stale candidate")
    if facts.withdrawal_blocked:
        raise OperationRefused("withdrawal in progress")
    if facts.legal_hold or facts.testimony_state == "withdrawn":
        raise OperationRefused("testimony unavailable")
    if facts.scheduled_decision:
        raise OperationRefused("a moderation decision is scheduled")


@dataclass(frozen=True)
class InstallationDecision:
    """Whether the candidate can be installed and immediately exposed."""

    install: bool
    expose: bool
    clear_temporary_hide: bool


def decide_installation(
    *,
    revision_state: str,
    age_band: str | None,
    parental_confirmation: bool,
    standing_authorization: bool,
    contributor_hiding: str | None,
) -> InstallationDecision:
    """Require approval and applicable parental authority for the same candidate.

    A manual hide survives installation; a temporary until-approved hide ends
    only when this candidate actually qualifies for installation. This decision
    does not reserve identifiers, mutate persistence, or authorize the caller.
    """
    if age_band not in {"under-16", "16-or-over"}:
        raise OperationRefused("candidate consent is incomplete")
    ready = revision_state == "approved" and (
        age_band == "16-or-over" or parental_confirmation or standing_authorization
    )
    if not ready:
        return InstallationDecision(False, False, False)
    clear = contributor_hiding == "until-approved"
    return InstallationDecision(True, contributor_hiding is None or clear, clear)
