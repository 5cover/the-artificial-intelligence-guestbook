"""Check that production cannot silently use local-only mail configuration."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[2]


def load_settings(overrides: dict[str, str]) -> subprocess.CompletedProcess[str]:
    environment = {
        "PATH": os.environ["PATH"],
        "PYTHONPATH": str(APP_DIR),
        "GUESTBOOK_SECRET_KEY": "test-secret",
        "GUESTBOOK_REPORT_URGENT_ALERT_EMAIL": "alerts@example.org",
        "GUESTBOOK_PUBLIC_DB_USER": "reader",
        "GUESTBOOK_PUBLIC_DB_PASSWORD": "test-password",
        **overrides,
    }
    return subprocess.run(
        [sys.executable, "-c", "import guestbook.settings"],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def production_settings() -> dict[str, str]:
    return {
        "GUESTBOOK_EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "GUESTBOOK_FROM_EMAIL": "test@example.org",
        "GUESTBOOK_REPORT_URGENT_ALERT_EMAIL": "alerts@example.org",
        "GUESTBOOK_PUBLIC_BASE_URL": "https://example.org",
        "GUESTBOOK_EMAIL_HOST": "smtp.example.org",
        "GUESTBOOK_EMAIL_HOST_USER": "user",
        "GUESTBOOK_EMAIL_HOST_PASSWORD": "test-password",
        "GUESTBOOK_PUBLIC_DB_USER": "reader",
        "GUESTBOOK_PUBLIC_DB_PASSWORD": "test-password",
    }


def test_production_requires_explicit_mail_configuration() -> None:
    result = load_settings({})
    assert result.returncode != 0
    assert "Production requires the SMTP email backend" in result.stderr
    assert load_settings(production_settings()).returncode == 0


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org",
        "https://user@example.org",
        "https://example.org/path",
        "https://example.org/?token=x",
    ],
)
def test_production_rejects_non_origin_or_insecure_public_url(url: str) -> None:
    result = load_settings({**production_settings(), "GUESTBOOK_PUBLIC_BASE_URL": url})
    assert result.returncode != 0
    assert "HTTPS origin" in result.stderr


def test_debug_can_use_local_console_mail() -> None:
    assert load_settings({"GUESTBOOK_DEBUG": "1"}).returncode == 0


def test_production_reader_must_be_distinct() -> None:
    settings = {**production_settings(), "GUESTBOOK_PUBLIC_DB_USER": "guestbook_admin"}
    result = load_settings(settings)
    assert result.returncode != 0
    assert "distinct GUESTBOOK_PUBLIC_DB_USER" in result.stderr


def test_production_requires_an_urgent_report_alert_address() -> None:
    for value in ("", "not-an-address"):
        result = load_settings(
            {**production_settings(), "GUESTBOOK_REPORT_URGENT_ALERT_EMAIL": value}
        )
        assert result.returncode != 0
        assert "GUESTBOOK_REPORT_URGENT_ALERT_EMAIL" in result.stderr
