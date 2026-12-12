import hashlib
import json

from django.conf import settings
from django.db import models
from django.utils import timezone


CURRENT_HASH_VERSION = 2


class AuditLog(models.Model):
    """Append-only, hash-chained audit trail.

    ISO/IEC 27001:2022 A.8.15 (logging) and A.5.28 (collection of evidence).
    Each record stores the SHA-256 of the previous record, so any edit or
    deletion breaks the chain and is detected by `verify_chain()`.
    """

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    actor_email = models.CharField(max_length=254, blank=True)
    action = models.CharField(max_length=64, db_index=True)
    object_type = models.CharField(max_length=64, blank=True, db_index=True)
    object_id = models.CharField(max_length=64, blank=True, db_index=True)
    object_repr = models.CharField(max_length=255, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    at = models.DateTimeField(default=timezone.now, db_index=True)
    prev_hash = models.CharField(max_length=64, blank=True)
    hash = models.CharField(max_length=64, unique=True)
    # Which fields the hash covers. 1: original records (left as written so the
    # chain still verifies); 2: adds object_repr and user_agent. actor_id is never
    # hashed because deleting a user sets it to NULL (actor_email is hashed).
    hash_version = models.PositiveSmallIntegerField(default=CURRENT_HASH_VERSION)

    class Meta:
        ordering = ["-id"]

    def compute_hash(self) -> str:
        fields = {
            "actor": self.actor_email,
            "action": self.action,
            "object_type": self.object_type,
            "object_id": self.object_id,
            "metadata": self.metadata,
            "ip": self.ip_address,
            "at": self.at.isoformat() if self.at else "",
            "prev": self.prev_hash,
        }
        if self.hash_version >= 2:
            fields.update(v=self.hash_version, object_repr=self.object_repr, user_agent=self.user_agent)
        body = json.dumps(fields, sort_keys=True, default=str)
        return hashlib.sha256(body.encode()).hexdigest()

    def save(self, *args, **kwargs):
        if self.pk:
            raise RuntimeError("Audit log records are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Audit log records cannot be deleted.")


class AuditChainCheck(models.Model):
    """Result of one verification of the whole chain (M10-R3). Read by auditChainStatus."""

    checked_at = models.DateTimeField(default=timezone.now, db_index=True)
    ok = models.BooleanField()
    first_broken_id = models.BigIntegerField(null=True, blank=True)
    records_checked = models.PositiveBigIntegerField(default=0)
    triggered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+", help_text="Empty for the nightly scheduled check")

    class Meta:
        ordering = ["-checked_at"]
        get_latest_by = "checked_at"
