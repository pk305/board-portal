import uuid

from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        MEETING = "MEETING"
        BOARD_PACK = "BOARD_PACK"
        MINUTES = "MINUTES"
        VOTE = "VOTE"
        ACTION_ITEM = "ACTION_ITEM"
        COMPLIANCE = "COMPLIANCE"
        RECORDS = "RECORDS"
        SECURITY = "SECURITY"
        APPROVAL = "APPROVAL"
        GENERAL = "GENERAL"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.GENERAL)
    title = models.CharField(max_length=255)
    body = models.TextField(blank=True)
    link = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    emailed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]


class NotificationPreference(models.Model):
    """Email on/off per user (M11-R3: in-app notifications are always kept)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_prefs")
    email_enabled = models.BooleanField(default=True)
