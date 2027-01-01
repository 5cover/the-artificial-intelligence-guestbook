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
    service_case = models.ForeignKey(
        "core.OperatorCase", null=True, on_delete=models.SET_NULL
    )
    recipient_kind = models.CharField(max_length=12)
    locale = models.CharField(max_length=2)
    state = models.CharField(max_length=12, default="pending")
    withheld_reason = models.CharField(max_length=20, null=True)
    attempts = models.PositiveIntegerField(null=True, default=0)
    failure = models.CharField(max_length=10, null=True)
    failure_reason = models.CharField(max_length=20, null=True)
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
                condition=models.Q(failure__isnull=True)
                | models.Q(failure__in=["transient", "permanent"]),
                name="outcome_failure_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    state__in=[
                        "pending",
                        "claimed",
                        "sent",
                        "ambiguous",
                        "failed",
                        "withheld",
                    ]
                ),
                name="outcome_state_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    recipient_kind__in=["account", "closure", "reporter", "custodian"]
                ),
                name="outcome_recipient_kind_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        state="withheld",
                        withheld_reason__isnull=False,
                        withheld_reason__in=["no-contact", "recipient-erased"],
                    )
                    | (
                        ~models.Q(state="withheld")
                        & models.Q(withheld_reason__isnull=True)
                    )
                ),
                name="outcome_withheld_reason_valid",
            ),
        ]
