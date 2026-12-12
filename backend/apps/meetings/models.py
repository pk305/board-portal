from django.conf import settings
from django.db import models

from apps.core.models import Classification, TimeStampedModel
from apps.entities.models import Board


class Meeting(TimeStampedModel):
    class MeetingType(models.TextChoices):
        ORDINARY = "ORDINARY", "Ordinary board meeting"
        SPECIAL = "SPECIAL", "Special board meeting"
        COMMITTEE = "COMMITTEE", "Committee meeting"
        AGM = "AGM", "Annual general meeting"
        EGM = "EGM", "Extraordinary general meeting"
        STRATEGY = "STRATEGY", "Strategy retreat"
        IN_CAMERA = "IN_CAMERA", "In-camera session"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SCHEDULED = "SCHEDULED", "Scheduled"
        PACK_PUBLISHED = "PACK_PUBLISHED", "Board pack published"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        CONCLUDED = "CONCLUDED", "Concluded"
        MINUTES_APPROVED = "MINUTES_APPROVED", "Minutes approved"
        CANCELLED = "CANCELLED", "Cancelled"

    board = models.ForeignKey(Board, on_delete=models.PROTECT, related_name="meetings")
    reference = models.CharField(max_length=40, blank=True, help_text="e.g. BRD/2026/Q4")
    title = models.CharField(max_length=255)
    meeting_type = models.CharField(max_length=16, choices=MeetingType.choices, default=MeetingType.ORDINARY)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField()
    location = models.CharField(max_length=255, blank=True)
    virtual_link = models.URLField(blank=True)
    classification = models.CharField(max_length=16, choices=Classification.choices, default=Classification.RESTRICTED)
    pack_published_at = models.DateTimeField(null=True, blank=True)
    late_publication_reason = models.TextField(
        blank=True, help_text="Why the pack was published inside the notice period (objective O2, decision WD2)"
    )
    quorum_confirmed = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-starts_at"]

    def __str__(self):
        return f"{self.title} ({self.starts_at:%d %b %Y})"

    def can_move_to(self, status: str) -> bool:
        return status in MEETING_TRANSITIONS.get(self.status, ())


# Workflow W2 / rule M03-R2. Every allowed change of a meeting's status; anything else is refused.
MEETING_TRANSITIONS: dict[str, tuple[str, ...]] = {
    Meeting.Status.DRAFT: (Meeting.Status.SCHEDULED, Meeting.Status.CANCELLED),
    Meeting.Status.SCHEDULED: (Meeting.Status.PACK_PUBLISHED, Meeting.Status.CANCELLED),
    Meeting.Status.PACK_PUBLISHED: (Meeting.Status.IN_PROGRESS, Meeting.Status.CANCELLED),
    Meeting.Status.IN_PROGRESS: (Meeting.Status.CONCLUDED,),
    Meeting.Status.CONCLUDED: (Meeting.Status.MINUTES_APPROVED,),
    Meeting.Status.MINUTES_APPROVED: (),
    Meeting.Status.CANCELLED: (),
}
# Reached only through their own step: publishing the pack (W3) and approving the minutes (W6).
MEETING_STATUSES_SET_BY_WORKFLOW = (Meeting.Status.PACK_PUBLISHED, Meeting.Status.MINUTES_APPROVED)


class AgendaItem(TimeStampedModel):
    class ItemType(models.TextChoices):
        PROCEDURAL = "PROCEDURAL", "Procedural"
        DECISION = "DECISION", "For approval / decision"
        DISCUSSION = "DISCUSSION", "For discussion"
        NOTING = "NOTING", "For noting"
        INFORMATION = "INFORMATION", "For information"

    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name="agenda_items")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")
    order = models.PositiveSmallIntegerField(default=0)
    number = models.CharField(max_length=10, blank=True, help_text="Display number, e.g. 4.2")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    item_type = models.CharField(max_length=16, choices=ItemType.choices, default=ItemType.DISCUSSION)
    presenter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    duration_minutes = models.PositiveSmallIntegerField(default=15)
    is_confidential = models.BooleanField(default=False, help_text="Restricted to voting members only")
    recused_users = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="recused_agenda_items",
                                           help_text="Members with a declared conflict - papers hidden, cannot vote")

    class Meta:
        ordering = ["meeting", "order"]

    def __str__(self):
        return f"{self.number} {self.title}".strip()


class Attendance(TimeStampedModel):
    class Rsvp(models.TextChoices):
        PENDING = "PENDING"
        ACCEPTED = "ACCEPTED"
        TENTATIVE = "TENTATIVE"
        DECLINED = "DECLINED"

    class Mode(models.TextChoices):
        IN_PERSON = "IN_PERSON"
        VIRTUAL = "VIRTUAL"

    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name="attendance")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance")
    rsvp = models.CharField(max_length=10, choices=Rsvp.choices, default=Rsvp.PENDING)
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.IN_PERSON)
    attended = models.BooleanField(null=True, help_text="Recorded by the secretary at the meeting")
    apology_note = models.CharField(max_length=500, blank=True)
    is_guest = models.BooleanField(default=False)

    class Meta:
        unique_together = [("meeting", "user")]


class Minutes(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        CHAIR_REVIEW = "CHAIR_REVIEW", "With chair for review"
        CIRCULATED = "CIRCULATED", "Circulated to members"
        APPROVED = "APPROVED", "Approved & signed"

    meeting = models.OneToOneField(Meeting, on_delete=models.CASCADE, related_name="minutes")
    content = models.TextField(help_text="Rich text (HTML/Markdown)")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    version = models.PositiveIntegerField(default=1)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    content_sha256 = models.CharField(max_length=64, blank=True, help_text="Hash frozen at approval")
    drafted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+", help_text="Who saved the current text (maker, rule MC5)")

    def can_move_to(self, status: str) -> bool:
        return status in MINUTES_TRANSITIONS.get(self.status, ())


# Workflow W6 / rule M05-R1. Approved minutes are locked (M05-R2).
MINUTES_TRANSITIONS: dict[str, tuple[str, ...]] = {
    Minutes.Status.DRAFT: (Minutes.Status.CHAIR_REVIEW,),
    Minutes.Status.CHAIR_REVIEW: (Minutes.Status.DRAFT, Minutes.Status.CIRCULATED),
    Minutes.Status.CIRCULATED: (Minutes.Status.DRAFT, Minutes.Status.APPROVED),
    Minutes.Status.APPROVED: (),
}


class MinutesVersion(models.Model):
    """Every saved text of the minutes (W6 step 1: each save is a new version)."""

    minutes = models.ForeignKey(Minutes, on_delete=models.CASCADE, related_name="versions")
    version = models.PositiveIntegerField()
    content = models.TextField()
    saved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version"]
        unique_together = [("minutes", "version")]


class ActionItem(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN"
        IN_PROGRESS = "IN_PROGRESS"
        DONE = "DONE"
        OVERDUE = "OVERDUE"
        CANCELLED = "CANCELLED"

    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name="action_items")
    agenda_item = models.ForeignKey(AgendaItem, null=True, blank=True, on_delete=models.SET_NULL, related_name="action_items")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="action_items")
    due_date = models.DateField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    completed_at = models.DateTimeField(null=True, blank=True)
    update_note = models.TextField(blank=True)

    class Meta:
        ordering = ["due_date"]
