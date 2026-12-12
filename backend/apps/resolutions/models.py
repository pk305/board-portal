"""Board resolutions, e-voting and circular (written) resolutions."""
import hashlib

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.entities.models import Board


class Resolution(TimeStampedModel):
    class ResolutionType(models.TextChoices):
        ORDINARY = "ORDINARY", "Ordinary (simple majority)"
        SPECIAL = "SPECIAL", "Special (75%)"
        UNANIMOUS = "UNANIMOUS", "Unanimous"

    class Method(models.TextChoices):
        IN_MEETING = "IN_MEETING", "Voted in meeting"
        ELECTRONIC = "ELECTRONIC", "Electronic vote"
        CIRCULAR = "CIRCULAR", "Circular / written resolution"

    class Status(models.TextChoices):
        DRAFT = "DRAFT"
        OPEN = "OPEN"
        PASSED = "PASSED"
        FAILED = "FAILED"
        WITHDRAWN = "WITHDRAWN"

    class Category(models.TextChoices):
        GENERAL = "GENERAL", "General"
        FINANCIAL = "FINANCIAL", "Financial statements / dividends"
        REINSURANCE = "REINSURANCE", "Reinsurance placement approval"
        INVESTMENT = "INVESTMENT", "Investment policy / mandate"
        RISK = "RISK", "Risk appetite / risk management"
        APPOINTMENT = "APPOINTMENT", "Appointments"
        POLICY = "POLICY", "Policy approval"
        REGULATORY = "REGULATORY", "Regulatory submission"

    board = models.ForeignKey(Board, on_delete=models.PROTECT, related_name="resolutions")
    meeting = models.ForeignKey("meetings.Meeting", null=True, blank=True, on_delete=models.SET_NULL, related_name="resolutions")
    agenda_item = models.ForeignKey("meetings.AgendaItem", null=True, blank=True, on_delete=models.SET_NULL, related_name="resolutions")
    reference = models.CharField(max_length=40, unique=True, help_text="e.g. RES/BRD/2026/014")
    title = models.CharField(max_length=255)
    body = models.TextField(help_text="'THAT the Board approves...'")
    category = models.CharField(max_length=16, choices=Category.choices, default=Category.GENERAL)
    resolution_type = models.CharField(max_length=12, choices=ResolutionType.choices, default=ResolutionType.ORDINARY)
    method = models.CharField(max_length=12, choices=Method.choices, default=Method.ELECTRONIC)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    secret_ballot = models.BooleanField(default=False)
    opens_at = models.DateTimeField(null=True, blank=True)
    closes_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    supporting_documents = models.ManyToManyField("documents.Document", blank=True, related_name="resolutions")
    outcome_note = models.TextField(blank=True)
    # M06-R1 / W5 step 4: who may vote is fixed when voting opens, so membership
    # changes mid-vote do not move the count base.
    eligible_voters = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="eligible_resolutions",
                                             help_text="Eligible voters, snapshotted when voting opens")
    voters_snapshot_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} {self.title}"

    @property
    def threshold_percent(self) -> float:
        return {"ORDINARY": 50.0001, "SPECIAL": 75.0, "UNANIMOUS": 100.0}[self.resolution_type]


class Vote(models.Model):
    class Choice(models.TextChoices):
        FOR = "FOR"
        AGAINST = "AGAINST"
        ABSTAIN = "ABSTAIN"

    resolution = models.ForeignKey(Resolution, on_delete=models.CASCADE, related_name="votes")
    voter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="votes")
    choice = models.CharField(max_length=8, choices=Choice.choices)
    comment = models.TextField(blank=True)
    cast_at = models.DateTimeField(auto_now_add=True)
    receipt_hash = models.CharField(max_length=64, help_text="Voter's verifiable receipt")

    class Meta:
        unique_together = [("resolution", "voter")]

    def make_receipt(self) -> str:
        raw = f"{self.resolution_id}|{self.voter_id}|{self.choice}|{self.cast_at.isoformat()}|{settings.SECRET_KEY}"
        return hashlib.sha256(raw.encode()).hexdigest()
