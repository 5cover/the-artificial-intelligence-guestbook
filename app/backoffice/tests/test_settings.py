import os
import subprocess
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[2]


def load_private(overrides: dict[str, str]) -> subprocess.CompletedProcess[str]:
    environment = {
        "PATH": os.environ["PATH"],
        "PYTHONPATH": str(APP_DIR),
        "GUESTBOOK_SECRET_KEY": "public-secret-for-test",
        "GUESTBOOK_DB_USER": "public_writer",
        "GUESTBOOK_PUBLIC_DB_USER": "public_reader",
        "GUESTBOOK_PUBLIC_DB_PASSWORD": "reader-test-password",
        "GUESTBOOK_EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "GUESTBOOK_FROM_EMAIL": "test@example.org",
        "GUESTBOOK_REPORT_URGENT_ALERT_EMAIL": "alerts@example.org",
        "GUESTBOOK_PUBLIC_BASE_URL": "https://example.org",
        "GUESTBOOK_EMAIL_HOST": "smtp.example.org",
        "GUESTBOOK_EMAIL_HOST_USER": "test",
        "GUESTBOOK_EMAIL_HOST_PASSWORD": "test-password",
        **overrides,
    }
    return subprocess.run(
        [sys.executable, "-c", "import backoffice.settings"],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def test_private_production_requires_distinct_key_and_role() -> None:
    assert load_private({}).returncode != 0
    assert (
        load_private(
            {"GUESTBOOK_MODERATOR_SECRET_KEY": "public-secret-for-test"}
        ).returncode
        != 0
    )
    settings = {
        "GUESTBOOK_MODERATOR_SECRET_KEY": "private-secret-for-test",
        "GUESTBOOK_MODERATOR_DB_USER": "public_writer",
        "GUESTBOOK_MODERATOR_DB_PASSWORD": "test",
    }
    assert load_private(settings).returncode != 0
    assert (
        load_private(
            {**settings, "GUESTBOOK_MODERATOR_DB_USER": "public_reader"}
        ).returncode
        != 0
    )
    assert (
        load_private(
            {**settings, "GUESTBOOK_MODERATOR_DB_USER": "moderator"}
        ).returncode
        == 0
    )
