from django.db import models


class SignInToken(models.Model):
    token_hash = models.CharField(max_length=64, unique=True)
    email = models.EmailField()
    created_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("created_at")),
                name="signin_expiry_after_creation",
            ),
            models.CheckConstraint(
                condition=models.Q(used_at__isnull=True)
                | (
                    models.Q(used_at__gte=models.F("created_at"))
                    & models.Q(used_at__lt=models.F("expires_at"))
                ),
                name="signin_use_in_validity_window",
            ),
        ]


class RateLimitEvent(models.Model):
    """One short-lived keyed event used to serialize and enforce abuse limits."""

    scope = models.CharField(max_length=32)
    key_digest = models.CharField(max_length=64)
    at = models.DateTimeField(db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["scope", "key_digest", "at"], name="rate_limit_lookup")
        ]
