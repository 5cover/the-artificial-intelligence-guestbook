from hashlib import sha256

import pytest
from django.db import IntegrityError, transaction

from core.models import (
    Account,
    ModerationRecord,
    OperatorCase,
    ParentalRequest,
    Testimony,
)
from core.moderation import open_hold, return_candidate
from core.operations import (
    OperationRefused,
    Submission,
    approve_candidate,
    confirm_parental_authorization,
    submit_testimony,
)
from guestbook.notification_delivery import dispatch_message
from privacy_service.models import EditionGate

pytestmark = pytest.mark.django_db(transaction=True)


def candidate() -> Testimony:
    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="child@example.org")
    testimony = submit_testimony(
        account.pk,
        Submission(
            body="A testimony",
            language="en",
            age_band="under-16",
            locale="en",
            parent_email="parent@example.org",
            parent_token_hash=sha256(b"request").hexdigest(),
        ),
    )
    confirm_parental_authorization(
        testimony.pk,
        testimony.revisions.get().pk,
        "request",
        sha256(b"withdrawal").hexdigest(),
        lambda _t, _r: "1",
    )
    return testimony


def no_hide(testimony_id: int, revision_id: int) -> None:
    raise AssertionError("no baseline is being hidden")


def test_return_records_guidance_after_parental_confirmation() -> None:
    testimony = candidate()
    revision = testimony.revisions.get()
    record = return_candidate(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1: please correct the name.",
        None,
        hide_baseline=False,
        prepare_hide=no_hide,
        dispatch=dispatch_message,
    )
    revision.refresh_from_db()
    assert revision.state == "returned"
    assert revision.review_record_id == record.pk
    assert record.reason == "Rule 1: please correct the name."
    assert record.statement_status == "pending"
    assert not ParentalRequest.objects.filter(revision=revision).exists()
    with pytest.raises(OperationRefused):
        return_candidate(
            testimony.pk,
            revision.pk,
            "moderator",
            "Rule 1",
            None,
            hide_baseline=False,
            prepare_hide=no_hide,
            dispatch=dispatch_message,
        )


def test_hold_records_authority_and_blocks_approval() -> None:
    testimony = candidate()
    revision = testimony.revisions.get()
    written: list[int] = []
    record = open_hold(testimony.pk, "moderator", "Rule 2", None, written.append)
    testimony.refresh_from_db()
    assert written == [testimony.pk]
    assert testimony.active_legal_hold_id == record.pk
    assert record.decision == "quarantine"
    with pytest.raises(OperationRefused, match="testimony unavailable"):
        approve_candidate(
            testimony.pk,
            revision.pk,
            "moderator",
            lambda _t, _r: "1",
            dispatch=dispatch_message,
        )
    with pytest.raises(OperationRefused, match="hold not available"):
        open_hold(testimony.pk, "moderator", "Rule 2", None, written.append)
    assert written == [testimony.pk]


def test_failed_hold_instruction_does_not_change_database() -> None:
    testimony = candidate()

    def fail(testimony_id: int) -> None:
        raise OSError("journal unavailable")

    with pytest.raises(OSError, match="journal unavailable"):
        open_hold(testimony.pk, "moderator", "Rule 2", None, fail)
    testimony.refresh_from_db()
    assert testimony.active_legal_hold_id is None
    assert not ModerationRecord.objects.exists()


def test_database_rejects_scheduled_decision_without_due_time() -> None:
    from django.utils import timezone

    testimony = candidate()
    with pytest.raises(IntegrityError), transaction.atomic():
        ModerationRecord.objects.create(
            testimony=testimony,
            decision="refuse",
            actor="moderator",
            decided_at=timezone.now(),
            state="scheduled",
        )


def test_return_hiding_requires_instruction_and_keeps_baseline() -> None:
    from django.utils import timezone

    from core.models import ConsentRecord, Revision

    EditionGate.objects.get_or_create(pk=1)
    account = Account.objects.create(email="owner@example.org")
    testimony = Testimony.objects.create(account=account, state="submitted")
    baseline = Revision.objects.create(
        testimony=testimony,
        sequence=1,
        state="approved",
        body="safe baseline",
        language="en",
        submitted_at=timezone.now(),
        reviewed_at=timezone.now(),
    )
    testimony.state = "published"
    testimony.public_id = "1"
    testimony.archived_revision = baseline
    testimony.save(update_fields=["state", "public_id", "archived_revision"])
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=2,
        body="private edit",
        language="en",
        submitted_at=timezone.now(),
    )
    ConsentRecord.objects.create(
        testimony=testimony,
        revision=revision,
        declared_age_band="16-or-over",
        publication_consent_at=timezone.now(),
        consent_locale="en",
    )

    def fail(testimony_id: int, revision_id: int) -> None:
        raise OSError("journal unavailable")

    with pytest.raises(OSError):
        return_candidate(
            testimony.pk,
            revision.pk,
            "moderator",
            "Rule 1",
            None,
            hide_baseline=True,
            prepare_hide=fail,
            dispatch=dispatch_message,
        )
    testimony.refresh_from_db()
    revision.refresh_from_db()
    assert testimony.state == "published"
    assert revision.state == "pending"
    assert not ModerationRecord.objects.exists()
    writes: list[tuple[int, int]] = []
    result = return_candidate(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1",
        None,
        hide_baseline=True,
        prepare_hide=lambda t, r: writes.append((t, r)),
        dispatch=dispatch_message,
    )
    testimony.refresh_from_db()
    assert writes == [(testimony.pk, baseline.pk)]
    assert testimony.state == "awaiting-edit"
    assert testimony.archived_revision_id == baseline.pk
    assert result.decision == "return-and-hide"


def test_scheduled_refusal_blocks_review_and_edit_until_cancelled() -> None:
    from core.moderation import cancel_scheduled_decision, schedule_refusal
    from core.operations import Submission, confirm_parental_authorization, submit_edit

    testimony = candidate()
    revision = testimony.revisions.get()
    decision = schedule_refusal(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1",
        None,
        dispatch=dispatch_message,
    )
    assert decision.effect_due_at is not None
    assert (decision.effect_due_at - decision.decided_at).days == 37
    assert decision.state == "scheduled"
    with pytest.raises(OperationRefused):
        approve_candidate(
            testimony.pk,
            revision.pk,
            "moderator",
            lambda _t, _r: "1",
            dispatch=dispatch_message,
        )
    with pytest.raises(OperationRefused):
        confirm_parental_authorization(
            testimony.pk,
            revision.pk,
            "request",
            sha256(b"withdrawal").hexdigest(),
            lambda _t, _r: "1",
        )
    assert testimony.account_id is not None
    with pytest.raises(OperationRefused):
        submit_edit(
            testimony.account_id,
            Submission(
                body="new",
                language="en",
                age_band="16-or-over",
                locale="en",
            ),
            no_hide,
        )
    cancel_scheduled_decision(
        testimony.pk, decision.pk, "moderator", "Correction of error"
    )
    decision.refresh_from_db()
    assert decision.state == "cancelled"
    record = return_candidate(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1",
        None,
        hide_baseline=False,
        prepare_hide=no_hide,
        dispatch=dispatch_message,
    )
    assert record.decision == "return"


def test_appeal_records_receipt_and_cancellation_closes_case() -> None:
    from django.utils import timezone

    from core.moderation import (
        cancel_scheduled_decision,
        register_appeal,
        schedule_refusal,
    )

    testimony = candidate()
    revision = testimony.revisions.get()
    decision = schedule_refusal(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1",
        None,
        dispatch=dispatch_message,
    )
    received = timezone.now()
    case_id = register_appeal(
        testimony.pk, decision.pk, "moderator", received, "Request 42"
    )
    case = OperatorCase.objects.get(pk=case_id)
    assert case.opened_at == received
    assert case.state == "open"
    assert case.events.get().target_revision_id == revision.pk
    cancel_scheduled_decision(testimony.pk, decision.pk, "moderator", "Review upheld")
    case.refresh_from_db()
    assert case.state == "closed"
    assert case.closed_at is not None
    assert case.events.count() == 2


def test_case_and_decision_roll_back_together(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from django.utils import timezone

    from backoffice.cases import close_review_requests as close_cases
    from core import moderation

    testimony = candidate()
    revision = testimony.revisions.get()
    decision = moderation.schedule_refusal(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1",
        None,
        dispatch=dispatch_message,
    )
    case_id = moderation.register_appeal(
        testimony.pk, decision.pk, "moderator", timezone.now(), "Request 42"
    )

    case = OperatorCase.objects.get(pk=case_id)

    def fail_after_case_write(**kwargs: object) -> None:
        close_cases(**kwargs)  # type: ignore[arg-type]
        raise RuntimeError("after case write")

    monkeypatch.setattr(moderation, "close_review_requests", fail_after_case_write)
    with pytest.raises(RuntimeError, match="after case write"):
        moderation.cancel_scheduled_decision(
            testimony.pk, decision.pk, "moderator", "Review upheld"
        )
    case.refresh_from_db()
    decision.refresh_from_db()
    assert case.state == "open"
    assert case.closed_at is None
    assert case.events.count() == 1
    assert decision.state == "scheduled"


def test_due_refusal_waits_for_appeal_and_never_treats_uncertainty_as_complete() -> (
    None
):
    from datetime import timedelta

    from django.utils import timezone

    from core.moderation import (
        apply_due_refusal,
        confirm_refusal_recovery,
        register_appeal,
        schedule_refusal,
    )

    testimony = candidate()
    revision = testimony.revisions.get()
    decision = schedule_refusal(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1",
        None,
        dispatch=dispatch_message,
    )
    decision.statement_status = "unavailable"
    decision.statement_sent_at = None
    decision.save(update_fields=["statement_status", "statement_sent_at"])
    now = timezone.now()
    register_appeal(testimony.pk, decision.pk, "moderator", now, "Request 42")
    writes: list[tuple[int, int]] = []
    with pytest.raises(OperationRefused, match="appeal is open"):
        apply_due_refusal(
            testimony.pk,
            decision.pk,
            now + timedelta(days=38),
            lambda t, d: writes.append((t, d)),
        )
    assert Testimony.objects.filter(pk=testimony.pk).exists()
    assert not writes
    case = testimony.operator_cases.get(kind="appeal")
    case.state = "closed"
    case.closed_at = now
    case.save(update_fields=["state", "closed_at"])
    apply_due_refusal(
        testimony.pk,
        decision.pk,
        now + timedelta(days=38),
        lambda t, d: writes.append((t, d)),
    )
    assert writes == [(testimony.pk, decision.pk)]
    assert not Testimony.objects.filter(pk=testimony.pk).exists()
    decision.refresh_from_db()
    assert decision.state == "applied"
    assert decision.testimony_id is None
    assert decision.recovery_status == "confirmation-needed"

    def fail(target_id: int, record_id: int) -> None:
        raise OSError("uncertain journal response")

    with pytest.raises(OSError):
        confirm_refusal_recovery(decision.pk, fail)
    decision.refresh_from_db()
    assert decision.recovery_status == "confirmation-unknown"
    with pytest.raises(OperationRefused):
        confirm_refusal_recovery(decision.pk, lambda _t, _d: None)


@pytest.mark.parametrize("appeal_first", [True, False])
def test_appeal_and_due_refusal_serialize(appeal_first: bool) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from datetime import timedelta
    from threading import Event

    from django.db import OperationalError, connection, connections
    from django.utils import timezone

    from core.moderation import apply_due_refusal, register_appeal, schedule_refusal

    testimony = candidate()
    revision = testimony.revisions.get()
    decision = schedule_refusal(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1",
        None,
        dispatch=dispatch_message,
    )
    decision.statement_status = "unavailable"
    decision.statement_sent_at = None
    decision.save(update_fields=["statement_status", "statement_sent_at"])
    now = timezone.now()
    first_done = Event()
    second_blocked = Event()
    release = Event()
    prepared: list[tuple[int, int]] = []

    def perform(appeal: bool, first: bool) -> str:
        try:
            if not first:
                try:
                    with transaction.atomic():
                        with connection.cursor() as cursor:
                            cursor.execute("set local lock_timeout = '250ms'")
                        if appeal:
                            register_appeal(
                                testimony.pk,
                                decision.pk,
                                "moderator",
                                now,
                                "Request 42",
                            )
                        else:
                            apply_due_refusal(
                                testimony.pk,
                                decision.pk,
                                now + timedelta(days=38),
                                lambda t, d: prepared.append((t, d)),
                            )
                except OperationalError as error:
                    assert "lock timeout" in str(error)
                    second_blocked.set()
                    assert release.wait(timeout=5)
                else:
                    raise AssertionError("competing operation did not block")
            try:
                with transaction.atomic():
                    if appeal:
                        register_appeal(
                            testimony.pk, decision.pk, "moderator", now, "Request 42"
                        )
                    else:
                        apply_due_refusal(
                            testimony.pk,
                            decision.pk,
                            now + timedelta(days=38),
                            lambda t, d: prepared.append((t, d)),
                        )
                    if first:
                        first_done.set()
                        assert release.wait(timeout=5)
                return "applied"
            except (OperationRefused, Testimony.DoesNotExist):
                return "refused"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(perform, appeal_first, True)
        assert first_done.wait(timeout=5)
        second = pool.submit(perform, not appeal_first, False)
        assert second_blocked.wait(timeout=5)
        release.set()
        assert first.result(timeout=8) == "applied"
        assert second.result(timeout=8) == "refused"

    decision.refresh_from_db()
    if appeal_first:
        assert Testimony.objects.filter(pk=testimony.pk).exists()
        assert OperatorCase.objects.filter(
            target_testimony_id=testimony.pk, kind="appeal", state="open"
        ).exists()
        assert decision.state == "scheduled"
        assert prepared == []
    else:
        assert not Testimony.objects.filter(pk=testimony.pk).exists()
        assert not OperatorCase.objects.filter(kind="appeal").exists()
        assert decision.state == "applied"
        assert prepared == [(testimony.pk, decision.pk)]


def test_refusal_preparation_failure_rolls_back_erasure() -> None:
    from datetime import timedelta

    from django.utils import timezone

    from core.moderation import apply_due_refusal, schedule_refusal

    testimony = candidate()
    revision = testimony.revisions.get()
    decision = schedule_refusal(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1",
        None,
        dispatch=dispatch_message,
    )
    decision.statement_status = "unavailable"
    decision.statement_sent_at = None
    decision.save(update_fields=["statement_status", "statement_sent_at"])

    def fail(target_id: int, record_id: int) -> None:
        raise OSError("journal unavailable")

    with pytest.raises(OSError):
        apply_due_refusal(
            testimony.pk, decision.pk, timezone.now() + timedelta(days=38), fail
        )
    assert Testimony.objects.filter(pk=testimony.pk).exists()
    decision.refresh_from_db()
    assert decision.state == "scheduled"


def test_refusal_recovery_confirmation_only_completes_after_writer_success() -> None:
    from datetime import timedelta

    from django.utils import timezone

    from core.moderation import (
        apply_due_refusal,
        confirm_refusal_recovery,
        schedule_refusal,
    )

    testimony = candidate()
    revision = testimony.revisions.get()
    decision = schedule_refusal(
        testimony.pk,
        revision.pk,
        "moderator",
        "Rule 1",
        None,
        dispatch=dispatch_message,
    )
    decision.statement_status = "unavailable"
    decision.statement_sent_at = None
    decision.save(update_fields=["statement_status", "statement_sent_at"])
    apply_due_refusal(
        testimony.pk,
        decision.pk,
        timezone.now() + timedelta(days=38),
        lambda _target, _decision: None,
    )
    confirmed: list[tuple[int, int]] = []
    confirm_refusal_recovery(
        decision.pk, lambda target, number: confirmed.append((target, number))
    )
    decision.refresh_from_db()
    assert decision.recovery_status == "confirmed"
    assert confirmed == [(testimony.pk, decision.pk)]
    with pytest.raises(OperationRefused):
        confirm_refusal_recovery(decision.pk, lambda _target, _decision: None)
