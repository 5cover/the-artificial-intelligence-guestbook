import os

os.environ.setdefault(
    "GUESTBOOK_SECRET_KEY", "tests-only-secret-key-not-used-anywhere-else"
)
os.environ["GUESTBOOK_EMAIL_BACKEND"] = "django.core.mail.backends.smtp.EmailBackend"
os.environ["GUESTBOOK_FROM_EMAIL"] = "test@example.org"
os.environ["GUESTBOOK_REPORT_URGENT_ALERT_EMAIL"] = "alerts@example.org"
os.environ["GUESTBOOK_PUBLIC_BASE_URL"] = "https://theaiguestbook.org"
os.environ["GUESTBOOK_EMAIL_HOST"] = "smtp.example.org"
os.environ["GUESTBOOK_EMAIL_HOST_USER"] = "test"
os.environ["GUESTBOOK_EMAIL_HOST_PASSWORD"] = "tests-only"
os.environ["GUESTBOOK_PUBLIC_DB_USER"] = "tests-only-reader"
os.environ["GUESTBOOK_PUBLIC_DB_PASSWORD"] = "tests-only-reader-password"

from guestbook.settings import *  # noqa: E402, F403

PUBLIC_BASE_URL = "https://theaiguestbook.org"
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
PUBLIC_READ_DATABASE = "default"
