from collections.abc import Callable
from hashlib import sha256

import pytest
from django.utils import timezone

from core.models import (
    Account,
    ConsentRecord,
    ModerationRecord,
    ParentalRequest,
    Testimony,
)
from core.operations import (
    OperationRefused,
    Submission,
    submit_testimony,
)
from core.operations import (
    approve_candidate as apply_approval,
)
from core.operations import (
    confirm_parental_authorization as apply_parental_confirmation,
)
from guestbook.notification_delivery import dispatch_message
from privacy_service.models import EditionGate

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def candidate() -> tuple[Testimony, int]:
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="child@example.org")
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="Hello",
            language="en",
            age_band="under-16",
            locale="en",
            parent_email="parent@example.org",
            parent_token_hash=sha256(b"request-token").hexdigest(),
        ),
    )
    return testimony, testimony.revisions.get().pk


def reserve(testimony_id: int, revision_id: int) -> str:
    assert testimony_id > 0 and revision_id > 0
    return "1"


def reserve_next(testimony_id: int, revision_id: int, latest: int) -> int:
    assert testimony_id > 0 and revision_id > 0
    return latest + 1


def approve_candidate(
    testimony_id: int,
    revision_id: int,
    moderator: str,
    reserve_id: Callable[[int, int], str],
    reserve_revision: Callable[[int, int, int], int] | None = reserve_next,
) -> str | None:
    return apply_approval(
        testimony_id,
        revision_id,
        moderator,
        reserve_id,
        reserve_revision,
        dispatch=dispatch_message,
    )


def confirm_parental_authorization(
    testimony_id: int,
    revision_id: int,
    token: str,
    withdrawal_hash: str,
    reserve_id: Callable[[int, int], str],
    reserve_revision: Callable[[int, int, int], int] | None = reserve_next,
) -> str | None:
    return apply_parental_confirmation(
        testimony_id, revision_id, token, withdrawal_hash, reserve_id, reserve_revision
    )


def test_approval_is_refused_before_parental_confirmation(
    candidate: tuple[Testimony, int],
) -> None:
    testimony, revision = candidate
    with pytest.raises(OperationRefused):
        approve_candidate(testimony.pk, revision, "moderator", reserve)
    testimony.refresh_from_db()
    assert testimony.public_id is None
    assert (
        confirm_parental_authorization(
            testimony.pk,
            revision,
            "request-token",
            sha256(b"withdrawal-token").hexdigest(),
            reserve,
        )
        is None
    )
    testimony.refresh_from_db()
    assert testimony.public_id is None
    assert not ParentalRequest.objects.exists()
    assert (
        ConsentRecord.objects.get(revision_id=revision).parental_consent_at is not None
    )
    assert approve_candidate(testimony.pk, revision, "moderator", reserve) == "1"


def test_return_and_refusal_are_refused_before_parental_confirmation(
    candidate: tuple[Testimony, int],
) -> None:
    from core.moderation import return_candidate, schedule_refusal

    testimony, revision = candidate
    with pytest.raises(OperationRefused):
        return_candidate(
            testimony.pk,
            revision,
            "moderator",
            "Rule 1",
            None,
            hide_baseline=False,
            prepare_hide=lambda _t, _r: None,
            dispatch=dispatch_message,
        )
    with pytest.raises(OperationRefused):
        schedule_refusal(
            testimony.pk,
            revision,
            "moderator",
            "Rule 1",
            None,
            dispatch=dispatch_message,
        )
    assert not ModerationRecord.objects.exists()
    assert ParentalRequest.objects.filter(revision_id=revision).exists()


def test_confirmation_does_not_publish_legacy_preapproved_candidate(
    candidate: tuple[Testimony, int],
) -> None:
    testimony, revision_id = candidate
    testimony.revisions.filter(pk=revision_id).update(state="approved")
    assert (
        confirm_parental_authorization(
            testimony.pk,
            revision_id,
            "request-token",
            sha256(b"withdrawal-token").hexdigest(),
            reserve,
        )
        is None
    )
    testimony.refresh_from_db()
    assert testimony.public_id is None
    assert testimony.revisions.get(pk=revision_id).state == "approved"


def test_confirmation_then_approval(candidate: tuple[Testimony, int]) -> None:
    testimony, revision = candidate
    assert (
        confirm_parental_authorization(
            testimony.pk,
            revision,
            "request-token",
            sha256(b"withdrawal-token").hexdigest(),
            reserve,
        )
        is None
    )
    assert approve_candidate(testimony.pk, revision, "moderator", reserve) == "1"


def test_failed_reservation_rolls_back_approval(
    candidate: tuple[Testimony, int],
) -> None:
    testimony, revision = candidate
    confirm_parental_authorization(
        testimony.pk,
        revision,
        "request-token",
        sha256(b"withdrawal-token").hexdigest(),
        reserve,
    )

    def fail(testimony_id: int, revision_id: int) -> str:
        raise OSError("journal unavailable")

    with pytest.raises(OSError):
        approve_candidate(testimony.pk, revision, "moderator", fail)
    assert testimony.revisions.get().state == "pending"
    assert not ModerationRecord.objects.exists()


def test_expired_parent_request_does_not_confirm(
    candidate: tuple[Testimony, int],
) -> None:
    testimony, revision = candidate
    ParentalRequest.objects.filter(revision_id=revision).update(
        expires_at=timezone.now()
    )
    with pytest.raises(OperationRefused):
        confirm_parental_authorization(
            testimony.pk,
            revision,
            "request-token",
            sha256(b"withdrawal-token").hexdigest(),
            reserve,
        )
    assert ParentalRequest.objects.exists()


def test_private_edit_rejects_published_testimony_without_writes() -> None:
    from core.operations import submit_private_edit

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    testimony = submit_testimony(
        account.pk, Submission("first", "en", "16-or-over", "en")
    )
    initial = testimony.revisions.get()
    approve_candidate(testimony.pk, initial.pk, "moderator", reserve)
    instructions: list[tuple[int, int]] = []

    with pytest.raises(OperationRefused, match="published edit is unavailable"):
        submit_private_edit(
            account.pk,
            Submission("edited", "en", "16-or-over", "en"),
            lambda t, r: instructions.append((t, r)),
            hide_until_approved=True,
        )

    assert not instructions
    assert testimony.revisions.count() == 1
    initial.refresh_from_db()
    assert initial.body == "first"


def test_conflicting_edit_stays_hidden_until_confirmed_and_approved() -> None:
    from core.operations import expire_parental_request, submit_edit

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    first = Submission("first", "en", "16-or-over", "en")
    testimony = submit_testimony(account.pk, first)
    initial = testimony.revisions.get()
    approve_candidate(testimony.pk, initial.pk, "moderator", reserve)
    edit = Submission(
        "edited",
        "en",
        "under-16",
        "en",
        parent_email="parent@example.org",
        parent_token_hash=sha256(b"edit-token").hexdigest(),
    )
    instructions: list[tuple[int, int]] = []
    candidate = submit_edit(account.pk, edit, lambda t, r: instructions.append((t, r)))
    testimony.refresh_from_db()
    assert testimony.state == "awaiting-edit"
    assert instructions == [(testimony.pk, initial.pk)]
    with pytest.raises(OperationRefused):
        approve_candidate(testimony.pk, candidate.pk, "moderator", reserve)
    assert testimony.revisions.get(pk=initial.pk).body == "first"
    request = ParentalRequest.objects.get(revision=candidate)
    ParentalRequest.objects.filter(pk=request.pk).update(expires_at=timezone.now())
    assert (
        expire_parental_request(testimony.pk, request.pk, timezone.now())
        == "edit-request-expired"
    )
    testimony.refresh_from_db()
    assert testimony.state == "awaiting-edit"
    assert testimony.archived_revision_id == initial.pk


@pytest.mark.parametrize(
    "hiding,requested", [(None, False), (None, True), ("manual", True)]
)
def test_edit_visibility_decision_agrees_with_adapter(
    hiding: str | None, requested: bool
) -> None:
    from core.domain import decide_edit_visibility
    from core.operations import submit_edit

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    testimony = submit_testimony(
        account.pk, Submission("first", "en", "16-or-over", "en")
    )
    baseline = testimony.revisions.get()
    approve_candidate(testimony.pk, baseline.pk, "moderator", reserve)
    Testimony.objects.filter(pk=testimony.pk).update(contributor_hiding=hiding)
    expected = decide_edit_visibility(
        baseline_id=baseline.pk,
        baseline_age_band="16-or-over",
        proposed_age_band="16-or-over",
        testimony_state="published",
        contributor_hiding=hiding,
        hide_until_approved=requested,
    )
    prepared: list[tuple[int, int]] = []
    submit_edit(
        account.pk,
        Submission("edit", "en", "16-or-over", "en"),
        lambda t, r: prepared.append((t, r)),
        hide_until_approved=requested,
    )
    testimony.refresh_from_db()
    assert testimony.state == expected.testimony_state
    assert testimony.contributor_hiding == expected.contributor_hiding
    assert prepared == (
        [(testimony.pk, expected.prepare_hide_revision_id)]
        if expected.prepare_hide_revision_id is not None
        else []
    )


def test_failed_hide_preparation_does_not_store_edit() -> None:
    from core.operations import submit_edit

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    testimony = submit_testimony(
        account.pk, Submission("first", "en", "16-or-over", "en")
    )
    initial = testimony.revisions.get()
    approve_candidate(testimony.pk, initial.pk, "moderator", reserve)

    def fail(testimony_id: int, revision_id: int) -> None:
        raise OSError("journal unavailable")

    with pytest.raises(OSError):
        submit_edit(
            account.pk,
            Submission(
                "edit",
                "en",
                "under-16",
                "en",
                parent_email="parent@example.org",
                parent_token_hash=sha256(b"parent-token").hexdigest(),
            ),
            fail,
        )
    testimony.refresh_from_db()
    assert testimony.state == "published"
    assert testimony.revisions.count() == 1


def test_private_edit_without_baseline_keeps_existing_hide_behavior() -> None:
    from core.operations import submit_edit

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    testimony = submit_testimony(
        account.pk, Submission("first", "en", "16-or-over", "en")
    )
    prepared: list[tuple[int, int]] = []
    submit_edit(
        account.pk,
        Submission("edit", "en", "16-or-over", "en"),
        lambda t, r: prepared.append((t, r)),
        hide_until_approved=True,
    )
    testimony.refresh_from_db()
    assert testimony.state == "submitted"
    assert testimony.contributor_hiding == "until-approved"
    assert prepared == []


def test_edit_approval_uses_exact_candidate_and_revision_reservation() -> None:
    from core.operations import submit_edit

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    first = Submission("first", "en", "16-or-over", "en")
    testimony = submit_testimony(account.pk, first)
    baseline = testimony.revisions.get()
    approve_candidate(testimony.pk, baseline.pk, "moderator", reserve)
    change = Submission("second", "en", "16-or-over", "en")
    old = submit_edit(account.pk, change, lambda _t, _r: None)
    current = submit_edit(account.pk, change, lambda _t, _r: None)
    with pytest.raises(OperationRefused):
        approve_candidate(testimony.pk, old.pk, "moderator", reserve)
    with pytest.raises(OperationRefused, match="revision reservation required"):
        approve_candidate(testimony.pk, current.pk, "moderator", reserve, None)
    current.refresh_from_db()
    assert current.state == "pending"
    reservations: list[tuple[int, int, int]] = []

    def record_reservation(testimony_id: int, revision_id: int, latest: int) -> int:
        number = latest + 1
        reservations.append((testimony_id, revision_id, number))
        return number

    assert (
        approve_candidate(
            testimony.pk,
            current.pk,
            "moderator",
            reserve,
            record_reservation,
        )
        == "1"
    )
    testimony.refresh_from_db()
    baseline.refresh_from_db()
    assert testimony.archived_revision_id == current.pk
    assert baseline.body is None
    assert reservations == [(testimony.pk, current.pk, 2)]


def test_standing_parental_authorization_covers_later_edit(
    candidate: tuple[Testimony, int],
) -> None:
    from core.operations import submit_edit

    testimony, initial = candidate
    confirm_parental_authorization(
        testimony.pk,
        initial,
        "request-token",
        sha256(b"withdrawal-token").hexdigest(),
        reserve,
    )
    approve_candidate(testimony.pk, initial, "moderator", reserve)
    assert testimony.account_id is not None
    edit = submit_edit(
        testimony.account_id,
        Submission("updated", "en", "under-16", "en"),
        lambda _t, _r: None,
    )
    from core.domain import decide_edit_supersession

    plan = decide_edit_supersession(
        current_revision_id=initial,
        baseline_revision_id=initial,
        old_request_id=None,
        proposed_age_band="under-16",
        standing_authorization=True,
    )
    assert plan.clear_revision_id is None and not plan.needs_parental_request
    assert testimony.revisions.get(pk=initial).body == "Hello"
    assert not ParentalRequest.objects.filter(revision=edit).exists()
    assert (
        approve_candidate(testimony.pk, edit.pk, "moderator", reserve, reserve_next)
        == "1"
    )


def test_unexposed_parent_confirmation_does_not_cover_replacement(
    candidate: tuple[Testimony, int],
) -> None:
    from core.domain import decide_edit_supersession
    from core.operations import submit_edit

    testimony, initial_id = candidate
    confirm_parental_authorization(
        testimony.pk,
        initial_id,
        "request-token",
        sha256(b"withdrawal-token").hexdigest(),
        reserve,
    )
    initial = testimony.revisions.get(pk=initial_id)
    assert initial.live_at is None and testimony.account_id is not None
    plan = decide_edit_supersession(
        current_revision_id=initial.pk,
        baseline_revision_id=None,
        old_request_id=None,
        proposed_age_band="under-16",
        standing_authorization=False,
    )
    with pytest.raises(OperationRefused, match="parental request required"):
        submit_edit(
            testimony.account_id,
            Submission("edit", "en", "under-16", "en"),
            lambda _t, _r: None,
        )
    initial.refresh_from_db()
    assert initial.body == "Hello" and testimony.revisions.count() == 1
    replacement = submit_edit(
        testimony.account_id,
        Submission(
            "edit",
            "en",
            "under-16",
            "en",
            parent_email="parent@example.org",
            parent_token_hash=sha256(b"new-token").hexdigest(),
        ),
        lambda _t, _r: None,
    )
    initial.refresh_from_db()
    assert plan.clear_revision_id == initial.pk and initial.body is None
    assert (
        plan.needs_parental_request
        and ParentalRequest.objects.filter(revision=replacement).exists()
    )

    old_request = ParentalRequest.objects.get(revision=replacement)
    replacement_plan = decide_edit_supersession(
        current_revision_id=replacement.pk,
        baseline_revision_id=None,
        old_request_id=old_request.pk,
        proposed_age_band="under-16",
        standing_authorization=False,
    )
    next_revision = submit_edit(
        testimony.account_id,
        Submission(
            "next",
            "en",
            "under-16",
            "en",
            parent_token_hash=sha256(b"another-token").hexdigest(),
        ),
        lambda _t, _r: None,
    )
    replacement.refresh_from_db()
    assert replacement_plan.delete_request_id == old_request.pk
    assert not ParentalRequest.objects.filter(pk=old_request.pk).exists()
    assert (
        replacement_plan.clear_revision_id == replacement.pk
        and replacement.body is None
    )
    assert (
        ParentalRequest.objects.get(revision=next_revision).parent_email
        == "parent@example.org"
    )


def test_under_16_identity_and_disclosure_invariants() -> None:
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    with pytest.raises(OperationRefused, match="identity"):
        submit_testimony(
            account.pk,
            Submission(
                "first",
                "en",
                "under-16",
                "en",
                parent_email="parent@example.org",
                parent_token_hash=sha256(b"parent-token").hexdigest(),
                identity_mode="named",
                display_name="A name",
            ),
        )
    with pytest.raises(OperationRefused, match="authorship"):
        submit_testimony(
            account.pk,
            Submission(
                "first",
                "en",
                "16-or-over",
                "en",
                authorship_provider="Provider",
            ),
        )
    assert not Testimony.objects.exists()


def test_identity_and_disclosure_replaced_and_cleared() -> None:
    from core.operations import submit_edit

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    testimony = submit_testimony(
        account.pk,
        Submission(
            "first",
            "en",
            "16-or-over",
            "en",
            identity_mode="pseudonymous",
            display_name="First name",
            authorship_uses=["drafting"],
            authorship_partial=False,
            authorship_provider="Provider",
            summary="First public revision",
        ),
    )
    baseline = testimony.revisions.get()
    approve_candidate(testimony.pk, baseline.pk, "moderator", reserve)
    edit = submit_edit(
        account.pk,
        Submission(
            "second",
            "en",
            "16-or-over",
            "en",
            identity_mode="pseudonymous",
            display_name="Second name",
            authorship_uses=["editing-proofreading"],
            authorship_partial=True,
        ),
        lambda _t, _r: None,
    )
    approve_candidate(testimony.pk, edit.pk, "moderator", reserve, reserve_next)
    baseline.refresh_from_db()
    edit.refresh_from_db()
    assert baseline.body is None
    assert baseline.display_name is None
    assert baseline.authorship_provider is None
    assert baseline.authorship_uses is None
    assert baseline.summary == "First public revision"
    assert edit.display_name == "Second name"
    assert edit.authorship_uses == ["editing-proofreading"]


def test_stored_parent_digest_does_not_authorize_confirmation(
    candidate: tuple[Testimony, int],
) -> None:
    testimony, revision = candidate
    digest = sha256(b"request-token").hexdigest()
    with pytest.raises(OperationRefused, match="parental request"):
        confirm_parental_authorization(
            testimony.pk,
            revision,
            digest,
            sha256(b"withdrawal-token").hexdigest(),
            reserve,
        )
    assert ParentalRequest.objects.filter(revision_id=revision).exists()


def test_concurrent_edits_serialize_and_supersede_the_first() -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import close_old_connections

    from core.operations import submit_edit

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    testimony = submit_testimony(
        account.pk, Submission("first", "en", "16-or-over", "en")
    )
    approve_candidate(testimony.pk, testimony.revisions.get().pk, "moderator", reserve)
    barrier = Barrier(2)

    def edit(body: str) -> int:
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            revision = submit_edit(
                account.pk,
                Submission(body, "en", "16-or-over", "en"),
                lambda _t, _r: None,
            )
            return revision.pk
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(edit, ["second", "third"]))
    revisions = list(testimony.revisions.order_by("sequence"))
    assert len(set(results)) == 2
    assert [revision.sequence for revision in revisions] == [1, 2, 3]
    assert revisions[1].body is None
    assert revisions[2].body in {"second", "third"}


def test_submission_rejects_control_characters_and_non_normalized_text() -> None:
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="person@example.org")
    for body in ("invalid\rbody", "cafe\u0301"):
        with pytest.raises(OperationRefused, match="testimony"):
            submit_testimony(account.pk, Submission(body, "en", "16-or-over", "en"))
    assert not Testimony.objects.exists()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("activity_domain", "invalid"),
        ("organization_type", "invalid"),
        ("relationship_to_ai", ["user", "user"]),
        ("ai_use_frequency", "daily"),
        ("attitude", "invalid"),
        ("country", "fr"),
        ("link", "javascript:alert(1)"),
        ("link", "https://"),
        ("language", "mul"),
        ("language", "invalid_tag"),
        ("tools_used", ["tool\nname"]),
    ],
)
def test_invalid_public_fields_do_not_record_a_contribution(
    field: str, value: object
) -> None:
    from dataclasses import replace
    from typing import Any, cast

    account = Account.objects.create(email="person@example.org")
    submission = Submission("first", "en", "16-or-over", "en")
    with pytest.raises(OperationRefused):
        submit_testimony(account.pk, replace(submission, **{field: cast(Any, value)}))
    account.refresh_from_db()
    assert not account.has_contributed
    assert not Testimony.objects.exists()


def test_prediction_may_use_full_specified_length() -> None:
    account = Account.objects.create(email="person@example.org")
    testimony = submit_testimony(
        account.pk,
        Submission("first", "en", "16-or-over", "en", prediction="x" * 2000),
    )
    assert testimony.revisions.get().prediction == "x" * 2000
    account.refresh_from_db()
    assert account.has_contributed


def test_parent_address_and_digest_are_validated() -> None:
    account = Account.objects.create(email="person@example.org")
    for address, digest in (
        ("not an email", sha256(b"token").hexdigest()),
        ("parent@example.org", "not-a-digest"),
    ):
        with pytest.raises(OperationRefused):
            submit_testimony(
                account.pk,
                Submission(
                    "first",
                    "en",
                    "under-16",
                    "en",
                    parent_email=address,
                    parent_token_hash=digest,
                ),
            )
    assert not Testimony.objects.exists()
