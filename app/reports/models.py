from django.db import models


class PendingReport(models.Model):
    """An unconfirmed report, inaccessible to moderation until proof of email."""

    testimony = models.ForeignKey("core.Testimony", on_delete=models.CASCADE)
    email = models.EmailField()
    locale = models.CharField(max_length=2)
    reason = models.CharField(max_length=20)
    grounds = models.CharField(max_length=5000)
    token_hash = models.CharField(max_length=64, unique=True)
    received_at = models.DateTimeField()
    expires_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("received_at")),
                name="report_pending_expiry_valid",
            ),
        ]


class Notice(models.Model):
    """A report accepted for custodian review, never a visibility decision."""

    case = models.ForeignKey(
        "core.OperatorCase", on_delete=models.PROTECT, related_name="notices"
    )
    received_at = models.DateTimeField()
    channel = models.CharField(max_length=12, default="form")
    reason = models.CharField(max_length=20)
    priority = models.CharField(max_length=10)
    confirmed_at = models.DateTimeField(null=True)
    testimony_public_id = models.CharField(max_length=30)
    notifier_contact = models.EmailField(null=True)
    reply_locale = models.CharField(max_length=2, null=True)
    grounds = models.CharField(max_length=5000)
    outcome = models.CharField(max_length=16, null=True)
    outcome_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(outcome__isnull=True, outcome_at__isnull=True)
                    | models.Q(outcome__isnull=False, outcome_at__isnull=False)
                ),
                name="notice_outcome_pair",
            ),
            models.CheckConstraint(
                condition=models.Q(priority__in=["urgent", "high", "normal", "low"]),
                name="notice_priority_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    reason__in=[
                        "csam",
                        "threat",
                        "doxxing",
                        "about-me",
                        "impersonation",
                        "secrets",
                        "defamation",
                        "other-illegal",
                        "harassment",
                        "spam",
                        "other",
                    ]
                ),
                name="notice_reason_valid",
            ),
        ]
