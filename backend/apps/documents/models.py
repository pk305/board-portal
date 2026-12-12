"""Board papers and records (ISO 15489 records management, ISO 27001 A.5.12-A.5.14, A.5.33)."""
from django.conf import settings
from django.db import models

from apps.core.models import Classification, SoftDeleteModel, TimeStampedModel
from apps.entities.models import Board


class Folder(TimeStampedModel):
    """Resource library folders (charters, policies, induction pack, regulatory...)."""

    board = models.ForeignKey(Board, null=True, blank=True, on_delete=models.CASCADE, related_name="folders",
                              help_text="Empty = visible to every portal user")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")
    name = models.CharField(max_length=200)
    classification = models.CharField(max_length=16, choices=Classification.choices, default=Classification.INTERNAL)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Document(SoftDeleteModel):
    class DocType(models.TextChoices):
        BOARD_PAPER = "BOARD_PAPER", "Board paper"
        BOARD_PACK = "BOARD_PACK", "Consolidated board pack"
        MINUTES = "MINUTES", "Signed minutes"
        RESOLUTION = "RESOLUTION", "Signed resolution"
        CHARTER = "CHARTER", "Board / committee charter"
        POLICY = "POLICY", "Policy"
        FINANCIAL_STATEMENT = "FINANCIAL_STATEMENT", "Financial statements / management accounts"
        ACTUARIAL_REPORT = "ACTUARIAL_REPORT", "Actuarial report"
        REGULATORY_RETURN = "REGULATORY_RETURN", "Regulatory return"
        REINSURANCE_TREATY = "REINSURANCE_TREATY", "Reinsurance placement slip / contract"
        AUDIT_REPORT = "AUDIT_REPORT", "Internal / external audit report"
        RISK_REPORT = "RISK_REPORT", "Risk report"
        INDUCTION = "INDUCTION", "Director induction material"
        OTHER = "OTHER", "Other"

    board = models.ForeignKey(Board, null=True, blank=True, on_delete=models.PROTECT, related_name="documents")
    folder = models.ForeignKey(Folder, null=True, blank=True, on_delete=models.SET_NULL, related_name="documents")
    meeting = models.ForeignKey("meetings.Meeting", null=True, blank=True, on_delete=models.PROTECT, related_name="documents")
    agenda_item = models.ForeignKey("meetings.AgendaItem", null=True, blank=True, on_delete=models.SET_NULL, related_name="documents")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    doc_type = models.CharField(max_length=24, choices=DocType.choices, default=DocType.BOARD_PAPER)
    classification = models.CharField(max_length=16, choices=Classification.choices, default=Classification.CONFIDENTIAL)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    current_version = models.ForeignKey("DocumentVersion", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    allow_download = models.BooleanField(default=False, help_text="If false, view-only in the secure viewer")
    watermark = models.BooleanField(default=True)
    # Records management (ISO 15489)
    retention_until = models.DateField(null=True, blank=True, help_text="Empty = retain permanently")
    legal_hold = models.BooleanField(default=False)
    disposal_approved_at = models.DateTimeField(null=True, blank=True)
    disposal_approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                             related_name="+")

    class Meta:
        ordering = ["agenda_item__order", "title"]

    def __str__(self):
        return self.title


class DocumentVersion(TimeStampedModel):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()
    file_key = models.CharField(max_length=512, help_text="Object storage key")
    file_name = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=127)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64, help_text="Integrity checksum (A.8.24)")
    change_note = models.CharField(max_length=500, blank=True)
    page_count = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-version_number"]
        unique_together = [("document", "version_number")]


class Annotation(TimeStampedModel):
    """Director's notes on a paper. Private by default."""

    version = models.ForeignKey(DocumentVersion, on_delete=models.CASCADE, related_name="annotations")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="annotations")
    page = models.PositiveIntegerField(default=1)
    x = models.FloatField(null=True, blank=True)
    y = models.FloatField(null=True, blank=True)
    highlighted_text = models.TextField(blank=True)
    note = models.TextField()
    shared_with_board = models.BooleanField(default=False)

    class Meta:
        ordering = ["page", "created_at"]


class DocumentAccessLog(models.Model):
    """Who opened/downloaded what - read receipts for the secretary (A.8.15)."""

    class Action(models.TextChoices):
        VIEW = "VIEW"
        DOWNLOAD = "DOWNLOAD"
        PRINT = "PRINT"

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="access_logs")
    version = models.ForeignKey(DocumentVersion, null=True, on_delete=models.SET_NULL)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    action = models.CharField(max_length=10, choices=Action.choices)
    at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-at"]
