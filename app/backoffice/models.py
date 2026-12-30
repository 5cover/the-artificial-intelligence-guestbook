from django.contrib.sessions.base_session import AbstractBaseSession
from django.db import models


class ModeratorCredential(models.Model):
    """Private authentication state, separate from contributor accounts."""

    name = models.CharField(max_length=100, unique=True)
    totp_secret = models.CharField(max_length=64)
    active = models.BooleanField(default=True)
    last_timecode = models.BigIntegerField(default=-1)
    failed_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True)
    session_version = models.PositiveIntegerField(default=1)


class RecoveryCode(models.Model):
    moderator = models.ForeignKey(ModeratorCredential, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)


class ModeratorSession(AbstractBaseSession):
    """Server-side private sessions, inaccessible to public-worker roles."""

    @classmethod
    def get_session_store_class(cls) -> type:
        from backoffice.session_backend import SessionStore

        return SessionStore
