from django.contrib.postgres.fields import ArrayField
from django.db import models


class Account(models.Model):
    email = models.EmailField(unique=True)
    locale = models.CharField(max_length=2, default="en")
    restricted = models.BooleanField(default=False)
    has_contributed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    last_sign_in_at = models.DateTimeField(null=True)
    restriction_reason = models.TextField(null=True)


class Testimony(models.Model):
    account = models.OneToOneField(Account, on_delete=models.PROTECT, null=True)
    state = models.CharField(max_length=20, default="submitted")
    public_id = models.CharField(max_length=30, unique=True, null=True)
    licence = models.CharField(max_length=20, null=True)
    archived_revision = models.ForeignKey(
        "Revision", on_delete=models.PROTECT, null=True, related_name="+"
    )
    active_legal_hold = models.ForeignKey(
        "ModerationRecord", on_delete=models.PROTECT, null=True, related_name="+"
    )
    contributor_hiding = models.CharField(max_length=20, null=True)
    received_at = models.DateTimeField(null=True)
    published_at = models.DateTimeField(null=True)
    withdrawn_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    state__in=["submitted", "published", "awaiting-edit", "withdrawn"]
                ),
                name="core_testimony_state_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(contributor_hiding__isnull=True)
                | models.Q(contributor_hiding__in=["manual", "until-approved"]),
                name="core_hiding_valid",
            ),
        ]


class PublicationProtection(models.Model):
    testimony = models.ForeignKey(Testimony, on_delete=models.CASCADE)
    source_kind = models.CharField(max_length=30)
    source_id = models.PositiveBigIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["testimony", "source_kind", "source_id"],
                name="publication_protection_source_unique",
            )
        ]


class Revision(models.Model):
    testimony = models.ForeignKey(
        Testimony, on_delete=models.PROTECT, related_name="revisions"
    )
    sequence = models.PositiveIntegerField()
    state = models.CharField(max_length=20, default="pending")
    body = models.TextField(null=True)
    search_text = models.TextField(null=True)
    language = models.CharField(max_length=35, null=True)
    identity_mode = models.CharField(max_length=16, null=True)
    display_name = models.CharField(max_length=100, null=True)
    country = models.CharField(max_length=2, null=True)
    region = models.CharField(max_length=100, null=True)
    profession = models.CharField(max_length=100, null=True)
    activity_domain = models.CharField(max_length=40, null=True)
    organization = models.CharField(max_length=200, null=True)
    organization_type = models.CharField(max_length=30, null=True)
    link = models.URLField(max_length=2000, null=True)
    authorship_uses = ArrayField(models.CharField(max_length=30), null=True)
    authorship_partial = models.BooleanField(null=True)
    authorship_uses_note = models.CharField(max_length=200, null=True)
    authorship_provider = models.CharField(max_length=100, null=True)
    authorship_product = models.CharField(max_length=100, null=True)
    authorship_model = models.CharField(max_length=100, null=True)
    authorship_model_version = models.CharField(max_length=100, null=True)
    authorship_mode_or_setting = models.CharField(max_length=200, null=True)
    authorship_inputs = models.TextField(null=True)
    authorship_workflow = models.TextField(null=True)
    authorship_changes_after = models.TextField(null=True)
    authorship_comment = models.TextField(null=True)
    summary = models.CharField(max_length=200, null=True)
    relationship_to_ai = ArrayField(models.CharField(max_length=30), null=True)
    ai_use_frequency = models.CharField(max_length=30, null=True)
    attitude = models.CharField(max_length=30, null=True)
    tools_used = ArrayField(models.CharField(max_length=100), null=True)
    prediction = models.TextField(null=True)
    prediction_horizon = models.PositiveIntegerField(null=True)
    submitted_at = models.DateTimeField()
    reviewed_at = models.DateTimeField(null=True)
    review_record = models.ForeignKey(
        "ModerationRecord", on_delete=models.PROTECT, null=True, related_name="+"
    )
    revision_number = models.PositiveIntegerField(null=True)
    live_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "testimony"], name="core_revision_id_testimony_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(state__in=["pending", "approved", "returned"]),
                name="core_revision_state_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(revision_number__isnull=True, live_at__isnull=True)
                    | models.Q(revision_number__isnull=False, live_at__isnull=False)
                ),
                name="core_revision_exposure_pair",
            ),
            models.UniqueConstraint(
                fields=["testimony", "sequence"], name="core_revision_sequence_unique"
            ),
            models.UniqueConstraint(
                fields=["testimony", "revision_number"],
                name="core_revision_number_unique",
            ),
        ]


class ConsentRecord(models.Model):
    testimony = models.ForeignKey(Testimony, on_delete=models.PROTECT)
    revision = models.OneToOneField(
        Revision, on_delete=models.SET_NULL, null=True, related_name="consent"
    )
    declared_age_band = models.CharField(max_length=20, null=True)
    publication_consent_at = models.DateTimeField()
    parental_consent_at = models.DateTimeField(null=True)
    parental_method = models.CharField(max_length=20, null=True)
    parent_withdrawal_token_hash = models.CharField(
        max_length=64, null=True, unique=True
    )
    consent_locale = models.CharField(max_length=2, null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        parental_consent_at__isnull=True, parental_method__isnull=True
                    )
                    | models.Q(
                        parental_consent_at__isnull=False,
                        parental_method__isnull=False,
                        parental_method="email-link",
                    )
                ),
                name="consent_parental_method_pair",
            ),
        ]


class ParentalRequest(models.Model):
    revision = models.OneToOneField(
        Revision, on_delete=models.CASCADE, related_name="parental_request"
    )
    parent_email = models.EmailField()
    token_hash = models.CharField(max_length=64, unique=True)
    sent_at = models.DateTimeField()
    expires_at = models.DateTimeField()


class ModerationRecord(models.Model):
    testimony = models.ForeignKey(Testimony, on_delete=models.SET_NULL, null=True)
    revision = models.ForeignKey(Revision, on_delete=models.SET_NULL, null=True)
    decision = models.CharField(max_length=30)
    actor = models.CharField(max_length=100)
    decided_at = models.DateTimeField()
    reason = models.CharField(max_length=1000, null=True)
    note = models.CharField(max_length=5000, null=True)
    state = models.CharField(max_length=12, default="applied")
    effect_due_at = models.DateTimeField(null=True)
    statement_status = models.CharField(max_length=16, default="pending")
    statement_sent_at = models.DateTimeField(null=True)
    effect_target_id = models.PositiveBigIntegerField(null=True)
    recovery_status = models.CharField(max_length=24, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["id", "testimony"], name="core_moderation_id_testimony_unique"
            ),
            models.UniqueConstraint(
                fields=["id", "revision"], name="core_moderation_id_revision_unique"
            ),
            models.UniqueConstraint(
                fields=["testimony"],
                condition=models.Q(state="scheduled"),
                name="one_scheduled_decision_per_testimony",
            ),
            models.CheckConstraint(
                condition=models.Q(state__in=["applied", "scheduled", "cancelled"]),
                name="moderation_state_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(state="applied", effect_due_at__isnull=True)
                    | models.Q(
                        state__in=["applied", "scheduled", "cancelled"],
                        decision__in=["refuse", "remove", "unreviewable"],
                        effect_due_at__isnull=False,
                        effect_due_at__gt=models.F("decided_at"),
                    )
                ),
                name="moderation_deferred_fields_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(statement_status="sent", statement_sent_at__isnull=False)
                    | models.Q(
                        statement_status__in=["pending", "withheld", "unavailable"],
                        statement_sent_at__isnull=True,
                    )
                ),
                name="moderation_statement_state_valid",
            ),
        ]


class OperatorCase(models.Model):
    kind = models.CharField(max_length=20)
    target_public_id = models.CharField(max_length=30, null=True)
    target_testimony = models.ForeignKey(
        Testimony, on_delete=models.SET_NULL, null=True, related_name="operator_cases"
    )
    opened_at = models.DateTimeField()
    deadline_at = models.DateTimeField(null=True)
    state = models.CharField(max_length=10, default="open")
    closed_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    kind__in=[
                        "moderation",
                        "report",
                        "appeal",
                        "privacy",
                        "edition",
                        "service",
                    ]
                ),
                name="operator_case_kind_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(state="closed", closed_at__isnull=False)
                    | models.Q(state__in=["open", "waiting"], closed_at__isnull=True)
                ),
                name="operator_case_state_valid",
            ),
        ]


class CaseEvent(models.Model):
    case = models.ForeignKey(
        OperatorCase, on_delete=models.CASCADE, related_name="events"
    )
    at = models.DateTimeField()
    actor = models.CharField(max_length=100, null=True)
    job_name = models.CharField(max_length=100, null=True)
    action = models.CharField(max_length=100)
    target_revision = models.ForeignKey(Revision, on_delete=models.SET_NULL, null=True)
    rule_or_request = models.CharField(max_length=200, null=True)
    outcome = models.CharField(max_length=10)
    follow_up = models.CharField(max_length=500, null=True)


class IdentificationRecord(models.Model):
    kind = models.CharField(max_length=10)
    email = models.EmailField()
    account_created_at = models.DateTimeField(null=True)
    at = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind__in=["account", "create", "edit", "delete"]),
                name="identification_kind_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        kind="account",
                        account_created_at__isnull=False,
                        account_created_at__lte=models.F("at"),
                    )
                    | models.Q(
                        kind__in=["create", "edit", "delete"],
                        account_created_at__isnull=True,
                    )
                ),
                name="identification_created_at_valid",
            ),
        ]
