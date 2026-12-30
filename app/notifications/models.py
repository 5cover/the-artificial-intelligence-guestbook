"""Durable ordinary outcome messages, not a credential or content store."""

from django.db import models


class OutcomeMessage(models.Model):
    account = models.ForeignKey("core.Account", null=True, on_delete=models.SET_NULL)
    template = models.CharField(max_length=40)
    moderation_record = models.OneToOneField(
        "core.ModerationRecord", null=True, on_delete=models.SET_NULL
    )
    public_at_decision = models.BooleanField(null=True)
    notice = models.ForeignKey("reports.Notice", null=True, on_delete=models.SET_NULL)
    locale = models.CharField(max_length=2)
    state = models.CharField(max_length=12, default="pending")
    created_at = models.DateTimeField()
    claimed_at = models.DateTimeField(null=True)
    completed_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["notice", "template"], name="one_notice_effect_per_template"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    template__in=[
                        "parental_expired_edit",
                        "parental_expired_submission",
                        "moderation_statement",
                        "report_received",
                        "report_urgent_alert",
                    ]
                ),
                name="outcome_template_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(locale__in=["en", "fr"]), name="outcome_locale_valid"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    state__in=["pending", "claimed", "sent", "ambiguous", "failed"]
                ),
                name="outcome_state_valid",
            ),
        ]
