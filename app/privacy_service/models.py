"""Persistent requests and shared edition activation boundary."""

from django.db import models


class EditionGate(models.Model):
    """One provisioned row serializes edition activation and protective actions."""


class EditionRelease(models.Model):
    edition_id = models.CharField(max_length=30, unique=True)
    state = models.CharField(max_length=20)
    digest = models.CharField(max_length=128, null=True)
    package_path = models.TextField(null=True)
    frozen_snapshot = models.JSONField(null=True)


class EditionMembership(models.Model):
    release = models.ForeignKey(
        EditionRelease, on_delete=models.PROTECT, related_name="membership"
    )
    testimony = models.ForeignKey("core.Testimony", on_delete=models.PROTECT)
    revision = models.ForeignKey("core.Revision", on_delete=models.SET_NULL, null=True)
    consent_path = models.CharField(max_length=10)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["release", "testimony"], name="edition_membership_unique"
            )
        ]


class WithdrawalRequest(models.Model):
    testimony = models.ForeignKey("core.Testimony", on_delete=models.PROTECT, null=True)
    account = models.ForeignKey("core.Account", on_delete=models.SET_NULL, null=True)
    target_testimony_id = models.PositiveBigIntegerField(null=True)
    target_account_id = models.PositiveBigIntegerField(null=True)
    scope = models.CharField(max_length=20)
    request_summary = models.TextField(null=True)
    requested_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True)
    completed_at = models.DateTimeField(null=True)
    erasure_committed_at = models.DateTimeField(null=True)
    journal_confirmed_at = models.DateTimeField(null=True)
    public_id = models.CharField(max_length=30, null=True)
    blocked = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(scope__in=["testimony", "account", "other"]),
                name="withdrawal_scope_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(scope="other")
                | models.Q(request_summary__isnull=False)
                | models.Q(completed_at__isnull=False),
                name="withdrawal_other_has_summary",
            ),
            models.CheckConstraint(
                condition=models.Q(verified_at__isnull=True)
                | models.Q(verified_at__gte=models.F("requested_at")),
                name="withdrawal_verification_after_request",
            ),
            models.CheckConstraint(
                condition=models.Q(completed_at__isnull=True)
                | (
                    models.Q(verified_at__isnull=False)
                    & models.Q(completed_at__gte=models.F("verified_at"))
                    & models.Q(testimony__isnull=True)
                ),
                name="withdrawal_completed_without_testimony",
            ),
        ]


class WithdrawalConfirmation(models.Model):
    request = models.ForeignKey(WithdrawalRequest, on_delete=models.CASCADE)
    testimony = models.ForeignKey("core.Testimony", on_delete=models.PROTECT, null=True)
    account = models.ForeignKey("core.Account", on_delete=models.SET_NULL, null=True)
    scope = models.CharField(max_length=20)
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(scope__in=["testimony", "account"]),
                name="withdrawal_proof_scope_valid",
            ),
        ]
