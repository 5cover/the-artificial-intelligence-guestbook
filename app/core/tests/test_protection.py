import pytest
from django.db import transaction

from archive_service.projection import public_status
from archive_service.tests.test_capture import published
from core.models import PublicationProtection, Testimony
from core.protection import is_protected, set_protection
from privacy_service.models import EditionGate

pytestmark = pytest.mark.django_db(transaction=True)


def test_distinct_protections_hide_the_public_view_without_overwriting_each_other() -> (
    None
):
    testimony = published()
    assert testimony.public_id is not None
    assert public_status(testimony.public_id) == "public"
    with transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        Testimony.objects.select_for_update().get(pk=testimony.pk)
        set_protection(testimony.pk, "withdrawal", 1)
        set_protection(testimony.pk, "withdrawal", 1)
        set_protection(testimony.pk, "withdrawal", 2)
    assert is_protected(testimony.pk)
    assert PublicationProtection.objects.filter(testimony=testimony).count() == 2
    assert public_status(testimony.public_id) == "missing"


def test_rolled_back_protection_does_not_change_public_visibility() -> None:
    testimony = published()
    assert testimony.public_id is not None
    with pytest.raises(RuntimeError, match="rollback"), transaction.atomic():
        EditionGate.objects.select_for_update().get(pk=1)
        Testimony.objects.select_for_update().get(pk=testimony.pk)
        set_protection(testimony.pk, "withdrawal", 1)
        raise RuntimeError("rollback")
    assert not is_protected(testimony.pk)
    assert public_status(testimony.public_id) == "public"


@pytest.mark.parametrize("protection_first", [False, True])
def test_protection_and_moderation_serialize_on_the_existing_gate(
    protection_first: bool,
) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from django.db import connections
    from django.utils import timezone

    from core.domain import OperationRefused
    from core.models import ConsentRecord, Revision
    from core.moderation import return_candidate

    testimony = published()
    assert testimony.public_id is not None
    revision = Revision.objects.create(
        testimony=testimony,
        sequence=2,
        state="pending",
        body="pending edit",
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
    first_effect = Event()
    second_started = Event()
    release_first = Event()

    def protect() -> str:
        try:
            if not protection_first:
                second_started.set()
            with transaction.atomic():
                EditionGate.objects.select_for_update().get(pk=1)
                Testimony.objects.select_for_update().get(pk=testimony.pk)
                set_protection(testimony.pk, "withdrawal", 1)
                if protection_first:
                    first_effect.set()
                    assert release_first.wait(timeout=5)
            return "protected"
        finally:
            connections.close_all()

    def moderate() -> str:
        try:
            if protection_first:
                second_started.set()
            try:
                with transaction.atomic():
                    return_candidate(
                        testimony.pk,
                        revision.pk,
                        "moderator",
                        "Please revise",
                        None,
                        hide_baseline=False,
                        prepare_hide=lambda _testimony, _revision: None,
                        dispatch=lambda _message: None,
                    )
                    if not protection_first:
                        first_effect.set()
                        assert release_first.wait(timeout=5)
                return "returned"
            except OperationRefused:
                return "refused"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(protect if protection_first else moderate)
        assert first_effect.wait(timeout=5)
        second = pool.submit(moderate if protection_first else protect)
        assert second_started.wait(timeout=5)
        release_first.set()
        first_result = first.result(timeout=8)
        second_result = second.result(timeout=8)
    assert (first_result, second_result) == (
        ("protected", "refused") if protection_first else ("returned", "protected")
    )
    revision.refresh_from_db()
    assert revision.state == ("pending" if protection_first else "returned")
    assert public_status(testimony.public_id) == "missing"
