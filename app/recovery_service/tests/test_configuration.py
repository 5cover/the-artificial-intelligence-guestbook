from dataclasses import replace

import pytest

from recovery_service.configuration import JournalConfiguration


def test_configuration_never_renders_credentials() -> None:
    config = JournalConfiguration(
        endpoint_url="https://objects.example.org",
        region="example",
        bucket="journal",
        recipient="age1example",
        identity="sample-private-identity",
        access_key="sample-access-key",
        secret_key="sample-secret-key",
        authentication_key=b"q" * 32,
    )
    assert "sample-private-identity" not in repr(config)
    assert "sample-access-key" not in repr(config)
    assert "sample-secret-key" not in repr(config)
    assert "qqqq" not in repr(config)
    with pytest.raises(ValueError, match="configuration"):
        replace(
            config, endpoint_url="http://objects.example.org"
        ).publication_reservations()
    with pytest.raises(ValueError, match="configuration"):
        replace(config, authentication_key=b"short").publication_reservations()


def test_settings_factory_requires_all_values_and_valid_recipient() -> None:
    import pyrage  # type: ignore[import-untyped]
    from django.test import override_settings

    from recovery_service.configuration import journal_configuration_from_settings

    identity = pyrage.x25519.Identity.generate()
    supplied = {
        "RECOVERY_JOURNAL_ENDPOINT": "https://objects.example.org",
        "RECOVERY_JOURNAL_REGION": "region",
        "RECOVERY_JOURNAL_BUCKET": "journal",
        "RECOVERY_JOURNAL_AGE_RECIPIENT": str(identity.to_public()),
        "RECOVERY_JOURNAL_AGE_IDENTITY": str(identity),
        "RECOVERY_JOURNAL_ACCESS_KEY": "fake-access-key",
        "RECOVERY_JOURNAL_SECRET_KEY": "fake-secret-key",
        "RECOVERY_JOURNAL_AUTHENTICATION_KEY_HEX": "ab" * 32,
    }
    with override_settings(**supplied):
        configuration = journal_configuration_from_settings()
        assert configuration.authentication_key == bytes.fromhex("ab" * 32)
    with override_settings(**{**supplied, "RECOVERY_JOURNAL_BUCKET": ""}):
        with pytest.raises(ValueError, match="RECOVERY_JOURNAL_BUCKET"):
            journal_configuration_from_settings()
    with override_settings(**{**supplied, "RECOVERY_JOURNAL_AGE_RECIPIENT": "invalid"}):
        with pytest.raises(ValueError, match="RECOVERY_JOURNAL_AGE_RECIPIENT"):
            journal_configuration_from_settings()
    with override_settings(
        **{**supplied, "RECOVERY_JOURNAL_AUTHENTICATION_KEY_HEX": "no"}
    ):
        with pytest.raises(ValueError, match="RECOVERY_JOURNAL_AUTHENTICATION_KEY_HEX"):
            journal_configuration_from_settings()


def test_settings_factory_rejects_missing_invalid_and_mismatched_identity() -> None:
    import traceback

    import pyrage
    from django.test import override_settings

    from recovery_service.configuration import journal_configuration_from_settings

    identity = pyrage.x25519.Identity.generate()
    supplied = {
        "RECOVERY_JOURNAL_ENDPOINT": "https://objects.example.org",
        "RECOVERY_JOURNAL_REGION": "region",
        "RECOVERY_JOURNAL_BUCKET": "journal",
        "RECOVERY_JOURNAL_AGE_RECIPIENT": str(identity.to_public()),
        "RECOVERY_JOURNAL_ACCESS_KEY": "fake-access-key",
        "RECOVERY_JOURNAL_SECRET_KEY": "fake-secret-key",
        "RECOVERY_JOURNAL_AUTHENTICATION_KEY_HEX": "ab" * 32,
    }
    for value in (
        "",
        "invalid-private-identity",
        str(pyrage.x25519.Identity.generate()),
    ):
        with override_settings(**supplied, RECOVERY_JOURNAL_AGE_IDENTITY=value):
            with pytest.raises(
                ValueError, match="RECOVERY_JOURNAL_AGE_IDENTITY"
            ) as error:
                journal_configuration_from_settings()
            assert not value or value not in "".join(
                traceback.format_exception(error.value)
            )
