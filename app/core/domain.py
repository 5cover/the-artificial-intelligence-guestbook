"""Framework-independent decisions for candidate review and publication."""

from dataclasses import dataclass


class OperationRefused(Exception):
    """The requested transition is not permitted for the current facts."""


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
