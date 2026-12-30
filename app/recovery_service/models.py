"""Unresolved protective evidence recovered from the independent journal."""

from django.db import models


class RecoveryCase(models.Model):
    """An exact recovered restriction that requires custodian reconciliation."""

    operation_id = models.UUIDField(primary_key=True)
    order = models.PositiveBigIntegerField()
    scope = models.CharField(max_length=30)
    testimony_id = models.PositiveBigIntegerField(null=True)
    revision_id = models.PositiveBigIntegerField(null=True)
    account_id = models.PositiveBigIntegerField(null=True)
    request_id = models.PositiveBigIntegerField(null=True)
    edition_ids = models.JSONField(default=list)
    missing_edition_ids = models.JSONField(default=list)
    committed_evidence = models.BooleanField(default=False)
    installed_hiding = models.BooleanField(default=False)
    installed_account_restriction = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True)


class ErasureInstruction(models.Model):
    """Content-free committed metadata needed to retry journal confirmation."""

    operation_id = models.UUIDField(primary_key=True)
    request_id = models.PositiveBigIntegerField(unique=True)
    scope = models.CharField(max_length=20)
    testimony_id = models.PositiveBigIntegerField(null=True)
    revision_id = models.PositiveBigIntegerField(null=True)
    account_id = models.PositiveBigIntegerField()
    public_id = models.PositiveBigIntegerField(null=True)
    order = models.PositiveBigIntegerField()
    effective_at = models.DateTimeField()
