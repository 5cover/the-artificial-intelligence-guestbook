import json
from typing import cast

import pyrage  # type: ignore[import-untyped]
import pytest
from django.db import connection, transaction

from recovery_service.restrictions import RecoveryRestrictions, RestrictionTarget
from recovery_service.tests.test_journal import KEY, Writer

pytestmark = pytest.mark.django_db(transaction=True)


def test_prepare_and_confirmation_follow_outer_commit() -> None:
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    journal = RecoveryRestrictions(writer, "bucket", str(identity.to_public()), KEY)
    target = RestrictionTarget(
        70, None, 80, "parental-editions-only", ("2027.0", "2027.1")
    )
    with transaction.atomic():
        journal.prepare(target)
        assert len(writer.calls) == 1
    assert len(writer.calls) == 2
    records = []
    for call in writer.calls:
        content = cast(bytes, pyrage.decrypt(cast(bytes, call["Body"]), [identity]))
        records.append(json.loads(content)["record"])
    assert records[0]["stage"] == "prepared"
    assert records[1]["stage"] == "committed"
    assert records[0]["operation_id"] == records[1]["operation_id"]
    assert records[0]["order"] == records[1]["order"]
    assert records[0]["request_id"] == 80
    assert records[0]["edition_ids"] == ["2027.0", "2027.1"]


def test_rollback_leaves_only_ambiguous_preparation() -> None:
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    journal = RecoveryRestrictions(writer, "bucket", str(identity.to_public()), KEY)
    with pytest.raises(RuntimeError, match="rollback"):
        with transaction.atomic():
            journal.prepare_hide(70, 71)
            raise RuntimeError("rollback")
    assert len(writer.calls) == 1


def test_failed_postcommit_confirmation_does_not_undo_committed_db_change() -> None:
    class ConfirmationFailure(Writer):
        def put_object(self, **kwargs: object) -> dict[str, object]:
            if self.calls:
                raise OSError("confirmation unavailable")
            return super().put_object(**kwargs)

    identity = pyrage.x25519.Identity.generate()
    writer = ConfirmationFailure()
    journal = RecoveryRestrictions(writer, "bucket", str(identity.to_public()), KEY)
    with pytest.raises(OSError, match="confirmation unavailable"):
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into recovery_revision_floor values (%s, %s)", [992000, 1]
                )
            journal.prepare_hide(70, 71)
    with connection.cursor() as cursor:
        cursor.execute(
            "select revision_floor from recovery_revision_floor where testimony_id = %s",
            [992000],
        )
        assert cursor.fetchone() == (1,)


def test_account_only_restriction_records_request_and_account() -> None:
    identity = pyrage.x25519.Identity.generate()
    writer = Writer()
    journal = RecoveryRestrictions(writer, "bucket", str(identity.to_public()), KEY)
    target = RestrictionTarget(None, None, 81, "account", account_id=90)
    with transaction.atomic():
        journal.prepare(target)
    plaintext = cast(
        bytes, pyrage.decrypt(cast(bytes, writer.calls[0]["Body"]), [identity])
    )
    record = json.loads(plaintext)["record"]
    assert record["scope"] == "account"
    assert record["account_id"] == 90
    assert record["request_id"] == 81
    assert record["testimony_id"] is None
