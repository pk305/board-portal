"""Board, committee and peer evaluations (ISO 37000 - effective governance review)."""
import uuid

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.entities.models import Board


class EvaluationCycle(TimeStampedModel):
    class Kind(models.TextChoices):
        BOARD = "BOARD", "Board effectiveness"
        COMMITTEE = "COMMITTEE", "Committee effectiveness"
        CHAIR = "CHAIR", "Chair evaluation"
        PEER = "PEER", "Director peer review"
        SKILLS = "SKILLS", "Skills matrix self-assessment"

    class Status(models.TextChoices):
        DRAFT = "DRAFT"
        OPEN = "OPEN"
        CLOSED = "CLOSED"

    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="evaluations")
    title = models.CharField(max_length=255)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.BOARD)
    year = models.PositiveSmallIntegerField()
    anonymous = models.BooleanField(default=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.DRAFT)
    opens_at = models.DateTimeField(null=True, blank=True)
    closes_at = models.DateTimeField(null=True, blank=True)


class EvaluationQuestion(models.Model):
    class Kind(models.TextChoices):
        RATING = "RATING", "Rating 1-5"
        TEXT = "TEXT", "Free text"

    cycle = models.ForeignKey(EvaluationCycle, on_delete=models.CASCADE, related_name="questions")
    section = models.CharField(max_length=120, help_text="e.g. Composition, Strategy, Risk oversight, Dynamics")
    text = models.TextField()
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.RATING)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order"]


class EvaluationSubmission(models.Model):
    """Tracks THAT someone responded (for completion %), never linked to answers when anonymous."""

    cycle = models.ForeignKey(EvaluationCycle, on_delete=models.CASCADE, related_name="submissions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("cycle", "user")]


class EvaluationAnswer(models.Model):
    """One answer. M09-R1: random UUID keys and no timestamp, so answers cannot be tied back to
    a submission by insertion order, sequential IDs or time."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(EvaluationQuestion, on_delete=models.CASCADE, related_name="answers")
    respondent = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+", help_text="Null when the cycle is anonymous")
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    text = models.TextField(blank=True)
