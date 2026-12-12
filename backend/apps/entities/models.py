"""Group structure: legal entities, boards and committees (ISO 37000 governance)."""
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class Entity(TimeStampedModel):
    """A legal entity in the group: holding company, brokers, actuarial, investments, technology."""

    name = models.CharField(max_length=200)
    short_name = models.CharField(max_length=40, blank=True)
    entity_type = models.CharField(max_length=32, help_text="Code from the ENTITY_TYPE list (core.ListOption)")
    registration_number = models.CharField(max_length=64, blank=True)
    tax_pin = models.CharField(max_length=32, blank=True, help_text="KRA PIN or local tax id")
    country = models.CharField(max_length=2, default="KE", help_text="ISO 3166-1 alpha-2")
    reporting_currency = models.CharField(max_length=3, default="KES", help_text="ISO 4217")
    regulator = models.CharField(max_length=120, blank=True, help_text="e.g. IRA Kenya, CMA, IRA Uganda")
    licence_number = models.CharField(max_length=64, blank=True)
    licence_expiry = models.DateField(null=True, blank=True)
    financial_year_end = models.CharField(max_length=5, default="12-31", help_text="MM-DD")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="subsidiaries")
    ownership_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "entities"

    def __str__(self):
        return self.short_name or self.name


class Board(TimeStampedModel):
    """A main board or a board committee."""

    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="boards")
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=32, default="MAIN_BOARD", help_text="Code from the COMMITTEE_KIND list (core.ListOption)")
    parent_board = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="committees")
    mandate = models.TextField(blank=True, help_text="Summary of the terms of reference / charter")
    quorum_percent = models.PositiveSmallIntegerField(default=50)
    min_meetings_per_year = models.PositiveSmallIntegerField(default=4)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["entity__name", "kind", "name"]

    def __str__(self):
        return f"{self.entity} - {self.name}"


class BoardMembership(TimeStampedModel):
    class Position(models.TextChoices):
        CHAIR = "CHAIR", "Chair"
        VICE_CHAIR = "VICE_CHAIR", "Vice chair"
        MEMBER = "MEMBER", "Member"
        SECRETARY = "SECRETARY", "Secretary"
        INVITEE = "INVITEE", "Standing invitee"

    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    position = models.CharField(max_length=16, choices=Position.choices, default=Position.MEMBER)
    is_voting = models.BooleanField(default=True)
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(null=True, blank=True)
    appointment_reference = models.CharField(max_length=120, blank=True, help_text="Resolution / regulator approval ref")
    regulator_approved_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["board", "position"]
        constraints = [
            models.UniqueConstraint(fields=["board", "user", "start_date"], name="uniq_membership_term"),
        ]

    def __str__(self):
        return f"{self.user} - {self.board} ({self.position})"

    @property
    def is_current(self) -> bool:
        today = timezone.localdate()
        return self.start_date <= today and (self.end_date is None or self.end_date >= today)
