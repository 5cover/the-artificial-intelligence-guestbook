import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
from typing import Literal
from unicodedata import category, normalize

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, validate_email
from django.db import connection, transaction
from django.utils import timezone
from jsonschema import Draft202012Validator  # type: ignore[import-untyped]

from accounts.rate_limits import consume_parental_limit
from archive_service.rendering import rendered_text
from backoffice.cases import review_request_pending

from .domain import (
    CandidateFacts,
    decide_edit_supersession,
    decide_edit_visibility,
    decide_installation,
    require_current_candidate,
)
from .domain import OperationRefused as OperationRefused
from .identification import record_identification
from .models import (
    Account,
    ConsentRecord,
    ModerationRecord,
    ParentalRequest,
    Revision,
    Testimony,
)
from .protection import is_protected
from .review_eligibility import require_review_authorization


@dataclass(frozen=True)
class Submission:
    body: str
    language: str
    age_band: Literal["under-16", "16-or-over"]
    locale: Literal["en", "fr"]
    parent_email: str | None = None
    parent_token_hash: str | None = None
    identity_mode: Literal["anonymous", "pseudonymous", "named"] = "anonymous"
    display_name: str | None = None
    country: str | None = None
    region: str | None = None
    profession: str | None = None
    activity_domain: str | None = None
    organization: str | None = None
    organization_type: str | None = None
    link: str | None = None
    authorship_uses: list[str] | None = None
    authorship_partial: bool | None = None
    authorship_uses_note: str | None = None
    authorship_provider: str | None = None
    authorship_product: str | None = None
    authorship_model: str | None = None
    authorship_model_version: str | None = None
    authorship_mode_or_setting: str | None = None
    authorship_inputs: str | None = None
    authorship_workflow: str | None = None
    authorship_changes_after: str | None = None
    authorship_comment: str | None = None
    summary: str | None = None
    relationship_to_ai: list[str] | None = None
    ai_use_frequency: str | None = None
    attitude: str | None = None
    tools_used: list[str] | None = None
    prediction: str | None = None
    prediction_horizon: int | None = None


def _moderation_notice_visibility(testimony: Testimony) -> bool:
    with connection.cursor() as cursor:
        cursor.execute(
            "select exists (select 1 from core_publication_eligibility "
            "where testimony_id = %s)",
            [testimony.pk],
        )
        return bool(cursor.fetchone()[0])


@lru_cache(maxsize=1)
def _public_field_validators() -> dict[str, Draft202012Validator]:
    schema_file = (
        Path(__file__).resolve().parents[2] / "archive/schema/testimony.schema.json"
    )
    definitions = json.loads(schema_file.read_text(encoding="utf-8"))["$defs"]
    return {
        name: Draft202012Validator(definitions[name])
        for name in ("identity", "authorship", "structured")
    }


def _validate_identity(submission: Submission) -> None:
    if submission.age_band not in {
        "under-16",
        "16-or-over",
    } or submission.locale not in {"en", "fr"}:
        raise OperationRefused("invalid age band or consent locale")
    body = submission.body.strip()
    if (
        not body
        or len(body) > 50000
        or body != normalize("NFC", body)
        or any(category(character) == "Cc" and character != "\n" for character in body)
        or not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", submission.language)
        or submission.language.lower() == "mul"
    ):
        raise OperationRefused("invalid testimony")
    if submission.identity_mode not in {"anonymous", "pseudonymous", "named"}:
        raise OperationRefused("invalid identity mode")
    if (submission.identity_mode == "anonymous") != (submission.display_name is None):
        raise OperationRefused("identity and display name do not agree")
    if submission.age_band == "under-16" and (
        submission.identity_mode == "named"
        or submission.region is not None
        or submission.organization is not None
        or submission.organization_type is not None
        or submission.link is not None
    ):
        raise OperationRefused("identity is not permitted for this age band")
    identity = {"mode": submission.identity_mode}
    for field in (
        "display_name",
        "country",
        "region",
        "profession",
        "activity_domain",
        "organization",
        "organization_type",
        "link",
    ):
        value = getattr(submission, field)
        if value is not None:
            identity[field] = value
    structured = {
        field: value
        for field in (
            "relationship_to_ai",
            "ai_use_frequency",
            "attitude",
            "tools_used",
            "prediction",
            "prediction_horizon",
        )
        if (value := getattr(submission, field)) is not None
    }
    validators = _public_field_validators()
    if not validators["identity"].is_valid(identity):
        raise OperationRefused("invalid identity fields")
    if not validators["structured"].is_valid(structured):
        raise OperationRefused("invalid structured fields")
    if submission.link is not None:
        if len(submission.link) > 2000:
            raise OperationRefused("invalid public link")
        try:
            URLValidator(schemes=["http", "https"])(submission.link)
        except ValidationError as error:
            raise OperationRefused("invalid public link") from error
    details = (
        submission.authorship_uses_note,
        submission.authorship_provider,
        submission.authorship_product,
        submission.authorship_model,
        submission.authorship_model_version,
        submission.authorship_mode_or_setting,
        submission.authorship_inputs,
        submission.authorship_workflow,
        submission.authorship_changes_after,
        submission.authorship_comment,
    )
    valid_uses = {
        "research-ideation",
        "structuring",
        "drafting",
        "translation",
        "editing-proofreading",
        "other",
    }
    if submission.authorship_uses is None:
        if submission.authorship_partial is not None or any(
            item is not None for item in details
        ):
            raise OperationRefused("authorship details need a disclosure")
    elif (
        not submission.authorship_uses
        or len(set(submission.authorship_uses)) != len(submission.authorship_uses)
        or not set(submission.authorship_uses).issubset(valid_uses)
        or submission.authorship_partial is None
    ):
        raise OperationRefused("invalid authorship disclosure")
    else:
        authorship = {
            "uses": submission.authorship_uses,
            "partial": submission.authorship_partial,
        }
        if not validators["authorship"].is_valid(authorship):
            raise OperationRefused("invalid authorship disclosure")
    if submission.prediction_horizon is not None and submission.prediction is None:
        raise OperationRefused("prediction horizon requires a prediction")
    if (
        submission.prediction_horizon is not None
        and submission.prediction_horizon < 2026
    ):
        raise OperationRefused("prediction horizon is out of range")
    lines = {
        "display_name": 100,
        "country": 2,
        "region": 100,
        "profession": 100,
        "organization": 200,
        "authorship_uses_note": 200,
        "authorship_provider": 100,
        "authorship_product": 100,
        "authorship_model": 100,
        "authorship_model_version": 100,
        "authorship_mode_or_setting": 200,
        "summary": 200,
    }
    for field, limit in lines.items():
        value = getattr(submission, field)
        if value is not None and (
            not value
            or len(value) > limit
            or value != value.strip()
            or value != normalize("NFC", value)
            or any(category(character) == "Cc" for character in value)
        ):
            raise OperationRefused(f"invalid {field}")
    for field in (
        "authorship_inputs",
        "authorship_workflow",
        "authorship_changes_after",
        "authorship_comment",
    ):
        value = getattr(submission, field)
        if value is not None and (
            not value
            or len(value) > 1000
            or value != normalize("NFC", value)
            or any(
                category(character) == "Cc" and character != "\n" for character in value
            )
        ):
            raise OperationRefused(f"invalid {field}")
    if submission.prediction is not None and (
        not submission.prediction
        or len(submission.prediction) > 2000
        or submission.prediction != normalize("NFC", submission.prediction)
        or any(
            category(character) == "Cc" and character != "\n"
            for character in submission.prediction
        )
    ):
        raise OperationRefused("invalid prediction")
    for tool in submission.tools_used or []:
        if (
            not tool
            or len(tool) > 100
            or tool != tool.strip()
            or tool != normalize("NFC", tool)
            or any(category(character) == "Cc" for character in tool)
        ):
            raise OperationRefused("invalid tool name")


def _revision_fields(submission: Submission) -> dict[str, object]:
    return {
        "identity_mode": submission.identity_mode,
        "display_name": submission.display_name,
        "country": submission.country,
        "region": submission.region,
        "profession": submission.profession,
        "activity_domain": submission.activity_domain,
        "organization": submission.organization,
        "organization_type": submission.organization_type,
        "link": submission.link,
        "authorship_uses": sorted(submission.authorship_uses)
        if submission.authorship_uses is not None
        else None,
        "authorship_partial": submission.authorship_partial,
        "authorship_uses_note": submission.authorship_uses_note,
        "authorship_provider": submission.authorship_provider,
        "authorship_product": submission.authorship_product,
        "authorship_model": submission.authorship_model,
        "authorship_model_version": submission.authorship_model_version,
        "authorship_mode_or_setting": submission.authorship_mode_or_setting,
        "authorship_inputs": submission.authorship_inputs,
        "authorship_workflow": submission.authorship_workflow,
        "authorship_changes_after": submission.authorship_changes_after,
        "authorship_comment": submission.authorship_comment,
        "summary": submission.summary,
        "relationship_to_ai": sorted(submission.relationship_to_ai)
        if submission.relationship_to_ai is not None
        else None,
        "ai_use_frequency": submission.ai_use_frequency,
        "attitude": submission.attitude,
        "tools_used": submission.tools_used,
        "prediction": submission.prediction,
        "prediction_horizon": submission.prediction_horizon,
    }


def _clear_revision_payload(revision: Revision) -> None:
    """Clear retired payload, retaining only an exposed revision's timeline summary."""
    fields = [
        "body",
        "search_text",
        "language",
        "identity_mode",
        "display_name",
        "country",
        "region",
        "profession",
        "activity_domain",
        "organization",
        "organization_type",
        "link",
        "authorship_uses",
        "authorship_partial",
        "authorship_uses_note",
        "authorship_provider",
        "authorship_product",
        "authorship_model",
        "authorship_model_version",
        "authorship_mode_or_setting",
        "authorship_inputs",
        "authorship_workflow",
        "authorship_changes_after",
        "authorship_comment",
        "relationship_to_ai",
        "ai_use_frequency",
        "attitude",
        "tools_used",
        "prediction",
        "prediction_horizon",
    ]
    if revision.live_at is None:
        fields.append("summary")
    for field in fields:
        setattr(revision, field, None)
    revision.save(update_fields=fields)


def _parent_address(address: str, account_email: str) -> str:
    normalized = address.strip().lower()
    try:
        validate_email(normalized)
    except ValidationError as error:
        raise OperationRefused("invalid parental email") from error
    if normalized.casefold() == account_email.strip().casefold():
        raise OperationRefused("parent and contributor addresses must differ")
    return normalized


@transaction.atomic
def submit_testimony(account_id: int, submission: Submission) -> Testimony:
    """Create a private testimony and evidence atomically, serialized by account."""
    account = Account.objects.select_for_update().get(pk=account_id)
    if account.restricted or Testimony.objects.filter(account=account).exists():
        raise OperationRefused("account cannot submit")
    body = submission.body.strip()
    if not body or len(body) > 50000 or not submission.language:
        raise OperationRefused("invalid testimony")
    _validate_identity(submission)
    if submission.age_band == "under-16":
        if not submission.parent_email or not submission.parent_token_hash:
            raise OperationRefused("parental request required")
        _parent_address(submission.parent_email, account.email)
        if not re.fullmatch(r"[0-9a-f]{64}", submission.parent_token_hash):
            raise OperationRefused("invalid parental token digest")
    now = timezone.now()
    if submission.age_band == "under-16":
        assert submission.parent_email is not None
        consume_parental_limit(submission.parent_email, now)
    testimony = Testimony.objects.create(
        account=account, received_at=now, licence="CC-BY-4.0"
    )
    if not account.has_contributed:
        account.has_contributed = True
        account.save(update_fields=["has_contributed"])
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        body=body,
        language=submission.language,
        submitted_at=now,
        **_revision_fields(submission),
    )
    ConsentRecord.objects.create(
        testimony=testimony,
        revision=revision,
        declared_age_band=submission.age_band,
        publication_consent_at=now,
        consent_locale=submission.locale,
    )
    if submission.age_band == "under-16":
        assert submission.parent_email is not None
        assert submission.parent_token_hash is not None
        ParentalRequest.objects.create(
            revision=revision,
            parent_email=_parent_address(submission.parent_email, account.email),
            token_hash=submission.parent_token_hash,
            sent_at=now,
            expires_at=now + timedelta(days=30),
        )
    record_identification("create", account.email, now)
    return testimony


def _current(testimony: Testimony, revision_id: int) -> Revision:
    revision = testimony.revisions.order_by("-sequence").first()

    require_current_candidate(
        CandidateFacts(
            selected_revision=revision_id,
            latest_revision=revision.pk if revision else None,
            revision_state=revision.state if revision else None,
            withdrawal_blocked=is_protected(testimony.pk),
            legal_hold=testimony.active_legal_hold_id is not None,
            testimony_state=testimony.state,
            scheduled_decision=ModerationRecord.objects.filter(
                testimony=testimony, state="scheduled"
            ).exists(),
        )
    )
    assert revision is not None
    return revision


def _install_if_ready(
    testimony: Testimony,
    revision: Revision,
    reserve: Callable[[int, int], str],
    reserve_revision: Callable[[int, int, int], int] | None,
) -> str | None:
    consent = revision.consent
    standing = (
        consent.declared_age_band == "under-16"
        and consent.parental_consent_at is None
        and has_standing_authorization(testimony, revision.sequence)
    )
    decision = decide_installation(
        revision_state=revision.state,
        age_band=consent.declared_age_band,
        parental_confirmation=consent.parental_consent_at is not None,
        standing_authorization=standing,
        contributor_hiding=testimony.contributor_hiding,
    )
    if not decision.install:
        return None
    if revision.body is None:
        raise OperationRefused("candidate body is missing")
    revision.search_text = rendered_text(revision.body)
    revision.save(update_fields=["search_text"])
    now = timezone.now()
    public_id = testimony.public_id
    previous = testimony.archived_revision
    first_publication = public_id is None
    if first_publication:
        public_id = reserve(testimony.pk, revision.pk)
        testimony.public_id = public_id
        testimony.published_at = now
    if decision.clear_temporary_hide:
        testimony.contributor_hiding = None
    if decision.expose:
        latest = (
            testimony.revisions.exclude(revision_number__isnull=True)
            .order_by("-revision_number")
            .first()
        )
        latest_number = 0 if latest is None else (latest.revision_number or 0)
        if reserve_revision is None:
            raise OperationRefused("revision reservation required")
        revision_number = reserve_revision(testimony.pk, revision.pk, latest_number)
        if revision_number <= latest_number:
            raise OperationRefused("revision reservation did not advance")
        revision.revision_number = revision_number
        revision.live_at = now
        revision.save(update_fields=["revision_number", "live_at"])
    testimony.archived_revision = revision
    testimony.state = "published"
    testimony.save(
        update_fields=[
            "archived_revision",
            "public_id",
            "published_at",
            "state",
            "contributor_hiding",
        ]
    )
    if previous is not None and previous.pk != revision.pk:
        _clear_revision_payload(previous)
    return public_id


@transaction.atomic
def approve_candidate(
    testimony_id: int,
    revision_id: int,
    moderator: str,
    reserve: Callable[[int, int], str],
    reserve_revision: Callable[[int, int, int], int] | None = None,
    *,
    dispatch: Callable[[int], None],
) -> str | None:
    """Approve the current candidate; commit publication only after reservation.

    The caller authenticates the moderator. Failure rolls back approval, but an
    externally reserved identifier can be skipped.
    """
    if not moderator:
        raise OperationRefused("moderator required")
    from privacy_service.models import EditionGate

    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    revision = _current(testimony, revision_id)
    if revision.state != "pending":
        raise OperationRefused("candidate already reviewed")
    require_review_authorization(revision)
    now = timezone.now()
    revision.state = "approved"
    revision.reviewed_at = now
    revision.save(update_fields=["state", "reviewed_at"])
    review = ModerationRecord.objects.create(
        testimony=testimony,
        revision=revision,
        decision="approve",
        actor=moderator,
        decided_at=now,
    )
    revision.review_record = review
    revision.save(update_fields=["review_record"])
    public_id = _install_if_ready(testimony, revision, reserve, reserve_revision)
    from notifications.service import queue_moderation_statement

    assert testimony.account is not None
    queue_moderation_statement(
        review.pk,
        testimony.account.pk,
        testimony.account.locale,
        now,
        visible_at_decision=_moderation_notice_visibility(testimony),
        dispatch=dispatch,
    )
    return public_id


@transaction.atomic
def confirm_parental_authorization(
    testimony_id: int,
    revision_id: int,
    token: str,
    withdrawal_hash: str,
    reserve: Callable[[int, int], str],
    reserve_revision: Callable[[int, int, int], int] | None = None,
) -> str | None:
    """Consume the current, unexpired parent request and record consent once.

    Confirmation makes a pending candidate eligible for later review. An older
    candidate already approved before confirmation is not installed automatically.
    """
    if not re.fullmatch(r"[0-9a-f]{64}", withdrawal_hash):
        raise OperationRefused("invalid withdrawal token digest")
    from privacy_service.models import EditionGate

    EditionGate.objects.select_for_update().get(pk=1)
    testimony = Testimony.objects.select_for_update().get(pk=testimony_id)
    revision = _current(testimony, revision_id)
    token_hash = sha256(token.encode("utf-8")).hexdigest()
    request = ParentalRequest.objects.filter(
        revision=revision, token_hash=token_hash
    ).first()
    now = timezone.now()
    if (
        request is None
        or request.expires_at <= now
        or testimony.account is None
        or request.parent_email.strip().casefold()
        == testimony.account.email.strip().casefold()
    ):
        raise OperationRefused("invalid parental request")
    consent = revision.consent
    if (
        consent.declared_age_band != "under-16"
        or consent.parental_consent_at is not None
    ):
        raise OperationRefused("parental confirmation not applicable")
    consent.parental_consent_at = now
    consent.parental_method = "email-link"
    consent.parent_withdrawal_token_hash = withdrawal_hash
    consent.save(
        update_fields=[
            "parental_consent_at",
            "parental_method",
            "parent_withdrawal_token_hash",
        ]
    )
    request.delete()
    return None


def has_standing_authorization(testimony: Testimony, before_sequence: int) -> bool:
    return ConsentRecord.objects.filter(
        testimony=testimony,
        parental_consent_at__isnull=False,
        parent_withdrawal_token_hash__isnull=False,
        revision__testimony=testimony,
        revision__live_at__isnull=False,
        revision__sequence__lt=before_sequence,
    ).exists()


@transaction.atomic
def set_contributor_hiding(
    account_id: int,
    mode: Literal["manual", "until-approved"] | None,
    record_visibility: Callable[[int, int | None, str | None], None],
    reserve_revision: Callable[[int, int, int], int],
) -> None:
    """Change the owner's visibility choice without changing review or hold state.

    The caller authenticates the account. The same edition gate as publication
    and withdrawal serializes eligibility changes before the account and testimony
    are loaded. The visibility recorder must durably prepare an ordered change,
    including its exact prior baseline, before this transaction commits; its
    record alone is not proof the transaction committed. Recovery must not apply
    an uncertain release to a restored older snapshot. Recorder failure rolls
    back the local change. Clearing hiding never overrides a hold or withdrawal.

    If an approved edit was installed while manually hidden, clearing the hide
    assigns its first public revision number only after independent reservation.
    Reservation failure also rolls back the visibility change; gaps are allowed.
    """
    from privacy_service.models import EditionGate

    if mode not in {None, "manual", "until-approved"}:
        raise OperationRefused("invalid contributor hiding")
    EditionGate.objects.select_for_update().get(pk=1)
    account = Account.objects.select_for_update().get(pk=account_id)
    testimony = Testimony.objects.select_for_update().get(account=account)
    if (
        testimony.public_id is None
        or testimony.state not in {"published", "awaiting-edit"}
        or testimony.active_legal_hold_id is not None
        or is_protected(testimony.pk)
    ):
        raise OperationRefused("testimony unavailable")
    if mode == "until-approved":
        candidate = testimony.revisions.order_by("-sequence").first()
        if (
            candidate is None
            or candidate.pk == testimony.archived_revision_id
            or candidate.state not in {"pending", "approved"}
        ):
            raise OperationRefused("no pending edit to hide until approval")
    if testimony.contributor_hiding == mode:
        return
    record_visibility(testimony.pk, testimony.archived_revision_id, mode)
    baseline = testimony.archived_revision
    if (
        mode is None
        and testimony.state == "published"
        and baseline is not None
        and baseline.revision_number is None
    ):
        latest = (
            testimony.revisions.exclude(revision_number__isnull=True)
            .order_by("-revision_number")
            .first()
        )
        latest_number = 0 if latest is None else (latest.revision_number or 0)
        revision_number = reserve_revision(testimony.pk, baseline.pk, latest_number)
        if revision_number <= latest_number:
            raise OperationRefused("revision reservation did not advance")
        baseline.revision_number = revision_number
        baseline.live_at = timezone.now()
        baseline.save(update_fields=["revision_number", "live_at"])
    testimony.contributor_hiding = mode
    testimony.save(update_fields=["contributor_hiding"])


@transaction.atomic
def submit_private_edit(
    account_id: int,
    submission: Submission,
    prepare_hide: Callable[[int, int], None],
    *,
    hide_until_approved: bool = False,
) -> Revision:
    """Submit an edit only while the testimony remains never published."""
    from privacy_service.models import EditionGate

    EditionGate.objects.select_for_update().get(pk=1)
    account = Account.objects.select_for_update().get(pk=account_id)
    testimony = Testimony.objects.select_for_update().get(account=account)
    if testimony.state != "submitted" or testimony.archived_revision_id is not None:
        raise OperationRefused("published edit is unavailable")
    return submit_edit(
        account_id, submission, prepare_hide, hide_until_approved=hide_until_approved
    )


@transaction.atomic
def submit_edit(
    account_id: int,
    submission: Submission,
    prepare_hide: Callable[[int, int], None],
    *,
    hide_until_approved: bool = False,
) -> Revision:
    """Store a candidate and any required protective hide atomically.

    The caller authenticates the account and supplies an independent durable
    hide instruction. Failure rolls back the edit; journal acknowledgement
    alone does not establish that the database transaction committed.
    """
    from privacy_service.models import EditionGate

    EditionGate.objects.select_for_update().get(pk=1)
    account = Account.objects.select_for_update().get(pk=account_id)
    testimony = Testimony.objects.select_for_update().get(account=account)
    if (
        account.restricted
        or testimony.active_legal_hold_id is not None
        or testimony.state == "withdrawn"
        or is_protected(testimony.pk)
        or ModerationRecord.objects.filter(
            testimony=testimony, state="scheduled"
        ).exists()
    ):
        raise OperationRefused("account cannot edit")
    body = submission.body.strip()
    if not body or len(body) > 50000 or not submission.language:
        raise OperationRefused("invalid testimony")
    _validate_identity(submission)
    current = testimony.revisions.order_by("-sequence").first()
    if current is None:
        raise OperationRefused("testimony has no candidate")
    old_request = ParentalRequest.objects.filter(revision=current).first()
    standing = submission.age_band == "under-16" and has_standing_authorization(
        testimony, current.sequence + 1
    )
    supersession = decide_edit_supersession(
        current_revision_id=current.pk,
        baseline_revision_id=testimony.archived_revision_id,
        old_request_id=old_request.pk if old_request is not None else None,
        proposed_age_band=submission.age_band,
        standing_authorization=standing,
    )
    parent_email = old_request.parent_email if old_request else submission.parent_email
    if supersession.needs_parental_request:
        if not parent_email or not submission.parent_token_hash:
            raise OperationRefused("parental request required")
        parent_email = _parent_address(parent_email, account.email)
        if not re.fullmatch(r"[0-9a-f]{64}", submission.parent_token_hash):
            raise OperationRefused("invalid parental token digest")
        consume_parental_limit(parent_email, timezone.now())
    baseline = testimony.archived_revision
    visibility = decide_edit_visibility(
        baseline_id=baseline.pk if baseline is not None else None,
        baseline_age_band=baseline.consent.declared_age_band
        if baseline is not None
        else None,
        proposed_age_band=submission.age_band,
        testimony_state=testimony.state,
        contributor_hiding=testimony.contributor_hiding,
        hide_until_approved=hide_until_approved,
    )
    if visibility.prepare_hide_revision_id is not None:
        prepare_hide(testimony.pk, visibility.prepare_hide_revision_id)
    if supersession.delete_request_id is not None:
        assert (
            old_request is not None and old_request.pk == supersession.delete_request_id
        )
        old_request.delete()
    if supersession.clear_revision_id is not None:
        assert current.pk == supersession.clear_revision_id
        _clear_revision_payload(current)
    now = timezone.now()
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=current.sequence + 1,
        body=body,
        language=submission.language,
        submitted_at=now,
        **_revision_fields(submission),
    )
    ConsentRecord.objects.create(
        testimony=testimony,
        revision=revision,
        declared_age_band=submission.age_band,
        publication_consent_at=now,
        consent_locale=submission.locale,
    )
    if supersession.needs_parental_request:
        assert parent_email is not None and submission.parent_token_hash is not None
        ParentalRequest.objects.create(
            revision=revision,
            parent_email=parent_email,
            token_hash=submission.parent_token_hash,
            sent_at=now,
            expires_at=now + timedelta(days=30),
        )
    testimony.state = visibility.testimony_state
    testimony.contributor_hiding = visibility.contributor_hiding
    testimony.save(update_fields=["state", "contributor_hiding"])
    record_identification("edit", account.email, now)
    return revision


@transaction.atomic
def resend_parental_request(
    account_id: int, revision_id: int, now: datetime
) -> tuple[str, str]:
    """Replace a current request's proof and return its address and raw new token.

    The authenticated owner must still own the current, unexpired candidate.
    Rate limiting and token replacement commit together; a refused request leaves
    the previous token valid. The caller must send the returned token to the parent.
    A delivery failure cannot restore the invalidated old token and requires retry.
    """
    account = Account.objects.select_for_update().get(pk=account_id)
    testimony = Testimony.objects.select_for_update().get(account=account)
    if account.restricted:
        raise OperationRefused("account cannot resend")
    revision = _current(testimony, revision_id)
    request = (
        ParentalRequest.objects.select_for_update().filter(revision=revision).first()
    )
    if request is None or request.expires_at <= now:
        raise OperationRefused("parental request is absent or expired")
    address = _parent_address(request.parent_email, account.email)
    consume_parental_limit(address, now)
    token = token_urlsafe(32)
    request.token_hash = sha256(token.encode()).hexdigest()
    request.sent_at = now
    request.expires_at = now + timedelta(days=30)
    request.save(update_fields=["token_hash", "sent_at", "expires_at"])
    return address, token


def due_parental_requests(now: datetime) -> list[tuple[int, int]]:
    """Return candidate identities; expiry rechecks each candidate under lock."""
    return list(
        ParentalRequest.objects.filter(expires_at__lte=now).values_list(
            "revision__testimony_id", "pk"
        )
    )


def lock_expiry_testimony(testimony_id: int) -> Testimony:
    """Lock an expiry target or refuse a disappeared testimony."""
    try:
        return Testimony.objects.select_for_update().get(pk=testimony_id)
    except Testimony.DoesNotExist as error:
        raise OperationRefused("testimony unavailable") from error


@transaction.atomic
def expire_parental_request(testimony_id: int, request_id: int, now: datetime) -> str:
    """Expire only the still-current due request, returning the notification outcome.

    A hold or a superseded, redeemed or renewed request is refused. The caller
    must send the contributor notification for a pending or approved candidate.
    """
    from privacy_service.models import EditionGate

    EditionGate.objects.select_for_update().get(pk=1)
    testimony = lock_expiry_testimony(testimony_id)
    if (
        testimony.active_legal_hold_id is not None
        or is_protected(testimony.pk)
        or ModerationRecord.objects.filter(
            testimony=testimony, state="scheduled"
        ).exists()
        or review_request_pending(testimony.pk)
    ):
        raise OperationRefused("testimony unavailable")
    current = testimony.revisions.order_by("-sequence").first()
    request = ParentalRequest.objects.filter(pk=request_id, revision=current).first()
    if request is None or request.expires_at > now:
        raise OperationRefused("request is not current and due")
    if (
        current is not None
        and current.state != "returned"
        and testimony.public_id is None
    ):
        raise OperationRefused("unpublished expiry requires durable recovery")
    request.delete()
    if current is not None and current.state == "returned":
        return "returned-request-expired"
    if testimony.public_id is not None:
        return "edit-request-expired"
    raise AssertionError(
        "only returned or previously published requests can expire here"
    )
