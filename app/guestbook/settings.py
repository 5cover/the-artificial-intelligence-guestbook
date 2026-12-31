import os
from pathlib import Path
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def env_flag(name: str) -> bool:
    return env(name, "0").strip().lower() in {"1", "true", "yes", "on"}


DEBUG = env_flag("GUESTBOOK_DEBUG")

SECRET_KEY = env("GUESTBOOK_SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured(
            "Set GUESTBOOK_SECRET_KEY, or GUESTBOOK_DEBUG=1 for local development."
        )
    SECRET_KEY = "local-development-only"

ALLOWED_HOSTS = [
    host
    for host in env("GUESTBOOK_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host
]

PROJECT_APPS = [
    "core",
    "accounts",
    "privacy_service",
    "archive_service",
    "backoffice",
    "recovery_service",
    "reports",
    "notifications",
]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    *PROJECT_APPS,
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "guestbook.middleware.GuestbookLocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "guestbook.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("GUESTBOOK_DB_NAME", "guestbook"),
        "USER": env("GUESTBOOK_DB_USER", "guestbook_admin"),
        "PASSWORD": env("GUESTBOOK_DB_PASSWORD"),
        "HOST": env("GUESTBOOK_DB_HOST", "127.0.0.1"),
        "PORT": env("GUESTBOOK_DB_PORT", "5432"),
    },
}

PUBLIC_READ_DATABASE = "default"
if not DEBUG:
    public_reader = env("GUESTBOOK_PUBLIC_DB_USER")
    public_password = env("GUESTBOOK_PUBLIC_DB_PASSWORD")
    if (
        not public_reader
        or not public_password
        or public_reader == DATABASES["default"]["USER"]
    ):
        raise ImproperlyConfigured(
            "Set a distinct GUESTBOOK_PUBLIC_DB_USER and GUESTBOOK_PUBLIC_DB_PASSWORD."
        )
    DATABASES["public"] = {
        **DATABASES["default"],
        "USER": public_reader,
        "PASSWORD": public_password,
    }
    PUBLIC_READ_DATABASE = "public"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("fr", "French")]
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"


SESSION_COOKIE_AGE = 30 * 24 * 60 * 60
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_REFERRER_POLICY = "no-referrer"

EMAIL_BACKEND = env("GUESTBOOK_EMAIL_BACKEND")
DEFAULT_FROM_EMAIL = env("GUESTBOOK_FROM_EMAIL")
REPORT_URGENT_ALERT_EMAIL = env("GUESTBOOK_REPORT_URGENT_ALERT_EMAIL")
PUBLIC_BASE_URL = env("GUESTBOOK_PUBLIC_BASE_URL")

if DEBUG:
    EMAIL_BACKEND = EMAIL_BACKEND or "django.core.mail.backends.console.EmailBackend"
    DEFAULT_FROM_EMAIL = DEFAULT_FROM_EMAIL or "contact@theaiguestbook.org"
    PUBLIC_BASE_URL = PUBLIC_BASE_URL or "http://127.0.0.1:8000"
else:
    from django.core.exceptions import ValidationError
    from django.core.validators import validate_email

    try:
        validate_email(REPORT_URGENT_ALERT_EMAIL)
    except ValidationError as exc:
        raise ImproperlyConfigured(
            "Set GUESTBOOK_REPORT_URGENT_ALERT_EMAIL to a valid address."
        ) from exc
    if EMAIL_BACKEND != "django.core.mail.backends.smtp.EmailBackend":
        raise ImproperlyConfigured("Production requires the SMTP email backend.")
    if not DEFAULT_FROM_EMAIL:
        raise ImproperlyConfigured("Set GUESTBOOK_FROM_EMAIL.")
    public_url = urlsplit(PUBLIC_BASE_URL)
    if (
        public_url.scheme != "https"
        or not public_url.hostname
        or public_url.username
        or public_url.password
        or public_url.query
        or public_url.fragment
        or public_url.path not in {"", "/"}
    ):
        raise ImproperlyConfigured("Set GUESTBOOK_PUBLIC_BASE_URL to an HTTPS origin.")

EMAIL_HOST = env("GUESTBOOK_EMAIL_HOST")
EMAIL_HOST_USER = env("GUESTBOOK_EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env("GUESTBOOK_EMAIL_HOST_PASSWORD")
EMAIL_PORT = int(env("GUESTBOOK_EMAIL_PORT", "587"))
EMAIL_USE_TLS = True
if not DEBUG and not all((EMAIL_HOST, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)):
    raise ImproperlyConfigured("Set the SMTP host, user and password.")

RECOVERY_JOURNAL_ENDPOINT = env("GUESTBOOK_RECOVERY_JOURNAL_ENDPOINT")
RECOVERY_JOURNAL_REGION = env("GUESTBOOK_RECOVERY_JOURNAL_REGION")
RECOVERY_JOURNAL_BUCKET = env("GUESTBOOK_RECOVERY_JOURNAL_BUCKET")
RECOVERY_JOURNAL_AGE_RECIPIENT = env("GUESTBOOK_RECOVERY_JOURNAL_AGE_RECIPIENT")
RECOVERY_JOURNAL_AGE_IDENTITY = env("GUESTBOOK_RECOVERY_JOURNAL_AGE_IDENTITY")
RECOVERY_JOURNAL_ACCESS_KEY = env("GUESTBOOK_RECOVERY_JOURNAL_ACCESS_KEY")
RECOVERY_JOURNAL_SECRET_KEY = env("GUESTBOOK_RECOVERY_JOURNAL_SECRET_KEY")
RECOVERY_JOURNAL_AUTHENTICATION_KEY_HEX = env(
    "GUESTBOOK_RECOVERY_JOURNAL_AUTHENTICATION_KEY_HEX"
)
