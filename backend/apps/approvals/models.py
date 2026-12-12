"""Maker-checker approval requests (doc 02 "Maker-checker rules", W8)."""
import uuid

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone


class ApprovalRequest(models.Model):
    """One proposed change, held until a different person approves it (MC-R1, MC-R2)."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Awaiting approval"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"
        SUPERSEDED = "SUPERSEDED", "Superseded"
        FAILED = "FAILED", "Could not be applied"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    action = models.CharField(max_length=48, db_index=True, help_text="Registered action code, see registry.py")
    rule = models.CharField(max_length=8, blank=True, help_text="Doc 02 rule, e.g. MC1")

    content_type = models.ForeignKey(ContentType, null=True, blank=True, on_delete=models.PROTECT)
    object_id = models.CharField(max_length=64, blank=True)
    target = GenericForeignKey("content_type", "object_id")
    # "One awaiting request per (action, target)": the target's identity, or an
    # action-supplied key for creates (e.g. the new user's email).
    target_key = models.CharField(max_length=255)
    target_label = models.CharField(max_length=255, blank=True)

    payload = models.JSONField(default=dict, blank=True, help_text="Proposed new values")
    before = models.JSONField(default=dict, blank=True, help_text="Snapshot of the target at submission")
    reason = models.TextField(help_text="Maker's reason (W8 step 1)")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)

    maker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="approvals_made")
    submitted_at = models.DateTimeField(default=timezone.now)
    checker = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="approvals_checked")
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_reason = models.TextField(blank=True)

    escalated_at = models.DateTimeField(null=True, blank=True)
    escalated_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="approvals_escalated")

    supporting_documents = models.ManyToManyField("documents.Document", blank=True, related_name="approval_requests")
    board = models.ForeignKey("entities.Board", null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="approval_requests")
    version = models.PositiveIntegerField(default=1)
    previous = models.OneToOneField("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="next")

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(fields=["action", "target_key"], condition=models.Q(status="PENDING"),
                                    name="one_pending_request_per_action_target"),
        ]
        indexes = [models.Index(fields=["content_type", "object_id", "status"])]

    def __str__(self):
        return f"{self.action} {self.target_label or self.target_key} ({self.status})"

    @property
    def is_pending(self) -> bool:
        return self.status == self.Status.PENDING


class InboxEscalation(models.Model):
    """Escalation marker for items from registered inbox sources (native workflows), so they are flagged once."""

    key = models.CharField(max_length=255, unique=True)
    escalated_at = models.DateTimeField(default=timezone.now)
    escalated_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
