"""Settings for a separately deployed, loopback-only private listener."""

import os

from django.core.exceptions import ImproperlyConfigured

from guestbook.settings import *  # noqa: F403
from guestbook.settings import DATABASES as PUBLIC_DATABASES
from guestbook.settings import DEBUG as PUBLIC_DEBUG
from guestbook.settings import SECRET_KEY as PUBLIC_SECRET_KEY

ROOT_URLCONF = "backoffice.private_urls"
SESSION_ENGINE = "backoffice.session_backend"
SESSION_COOKIE_NAME = "guestbook_moderator_session"
CSRF_COOKIE_NAME = "guestbook_moderator_csrf"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

moderator_key = os.environ.get("GUESTBOOK_MODERATOR_SECRET_KEY", "")
moderator_user = os.environ.get("GUESTBOOK_MODERATOR_DB_USER", "")
moderator_password = os.environ.get("GUESTBOOK_MODERATOR_DB_PASSWORD", "")
if not PUBLIC_DEBUG:
    if not moderator_key or moderator_key == PUBLIC_SECRET_KEY:
        raise ImproperlyConfigured("Set an independent GUESTBOOK_MODERATOR_SECRET_KEY.")
    if (
        not moderator_user
        or not moderator_password
        or moderator_user == PUBLIC_DATABASES["default"]["USER"]
        or moderator_user == PUBLIC_DATABASES.get("public", {}).get("USER")
    ):
        raise ImproperlyConfigured("Set distinct moderator database credentials.")
SECRET_KEY = moderator_key or PUBLIC_SECRET_KEY
DATABASES = {
    **PUBLIC_DATABASES,
    "default": {
        **PUBLIC_DATABASES["default"],
        "USER": moderator_user or PUBLIC_DATABASES["default"]["USER"],
        "PASSWORD": moderator_password or PUBLIC_DATABASES["default"]["PASSWORD"],
    },
}
