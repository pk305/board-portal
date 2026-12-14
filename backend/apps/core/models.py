"""Shared abstract models and enumerations used across the portal."""
import uuid

from django.conf import settings
from django.db import models


class Classification(models.TextChoices):
    """Information classification scheme - ISO/IEC 27001:2022 A.5.12 / A.5.13."""

    PUBLIC = "PUBLIC", "Public"
    INTERNAL = "INTERNAL", "Internal"
    CONFIDENTIAL = "CONFIDENTIAL", "Confidential"
    RESTRICTED = "RESTRICTED", "Strictly confidential (board only)"


class TimeStampedModel(models.Model):
    """UUID primary key + creation/update metadata for traceability."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class SoftDeleteQuerySet(models.QuerySet):
    def alive(self):
        return self.filter(deleted_at__isnull=True)


class SoftDeleteModel(TimeStampedModel):
    """Records are never hard-deleted from the UI (ISO 15489 records integrity)."""

    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = SoftDeleteQuerySet.as_manager()

    class Meta:
        abstract = True


class SystemSettings(models.Model):
    """Portal-wide security policy, edited by administrators (ISO/IEC 27001 A.8.5, A.5.15).

    A single row (pk=1); read it through `SystemSettings.load()`. Server configuration
    is a floor: when settings.MFA_REQUIRED is on, MFA stays mandatory whatever is stored here.
    """

    session_idle_timeout_minutes = models.PositiveSmallIntegerField(default=30)
    login_max_failed_attempts = models.PositiveSmallIntegerField(default=5)
    login_lockout_minutes = models.PositiveSmallIntegerField(default=30)
    mfa_required = models.BooleanField(default=False)

    # Board business rules: open decisions in documents 02 and 03, set here by their owners.
    class LatePackPolicy(models.TextChoices):
        BLOCK = "BLOCK", "Block publication"
        ALLOW_WITH_REASON = "ALLOW_WITH_REASON", "Allow with a recorded reason"

    pack_notice_days = models.PositiveSmallIntegerField(default=7, help_text="Objective O2: packs published this many days ahead")
    late_pack_policy = models.CharField(max_length=20, choices=LatePackPolicy.choices,
                                        default=LatePackPolicy.ALLOW_WITH_REASON, help_text="Decision WD2")
    in_meeting_vote_requires_quorum = models.BooleanField(default=True, help_text="Decision WD1")
    circular_resolution_max_days = models.PositiveSmallIntegerField(default=14, help_text="Decision WD3")
    electronic_votes_allowed = models.BooleanField(default=True, help_text="Decision D3")
    circular_resolutions_allowed = models.BooleanField(default=True, help_text="Decision D3")
    checker_escalation_working_days = models.PositiveSmallIntegerField(default=5, help_text="Decision D4, rule MC-R8")

    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        verbose_name = "system settings"
        verbose_name_plural = "system settings"

    def __str__(self):
        return "System settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls) -> "SystemSettings":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def mfa_enforced_by_server(self) -> bool:
        return bool(settings.MFA_REQUIRED)

    @property
    def effective_mfa_required(self) -> bool:
        return self.mfa_enforced_by_server or self.mfa_required


class ListOption(models.Model):
    """An entry in an administrator-maintained list (document 02, M02-R5).

    Entity types and committee kinds are configurable rather than fixed in code.
    Records keep the `code`; deactivating an option hides it from new records only.
    """

    class ListName(models.TextChoices):
        ENTITY_TYPE = "ENTITY_TYPE", "Entity type"
        COMMITTEE_KIND = "COMMITTEE_KIND", "Board or committee kind"

    list_name = models.CharField(max_length=32, choices=ListName.choices)
    code = models.CharField(max_length=32)
    label = models.CharField(max_length=120)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["list_name", "sort_order", "label"]
        unique_together = [("list_name", "code")]

    def __str__(self):
        return self.label

    @classmethod
    def label_for(cls, list_name: str, code: str) -> str:
        from apps.core.request_cache import memo

        # One query per list per GraphQL query, not one per row.
        labels = memo(("list_labels", list_name),
                      lambda: dict(cls.objects.filter(list_name=list_name).values_list("code", "label")))
        return labels.get(code) or code.replace("_", " ").capitalize()
