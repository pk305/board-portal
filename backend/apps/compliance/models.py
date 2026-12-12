"""Compliance management (ISO 37301), conflicts of interest & director obligations."""
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.entities.models import Board, Entity
from apps.risk.models import BoardApprovalLink


class RegulatoryObligation(TimeStampedModel):
    """Regulatory filing / obligation calendar (e.g. IRA quarterly returns, CMA, ODPC, KRA)."""

    class Frequency(models.TextChoices):
        ONE_OFF = "ONE_OFF"
        MONTHLY = "MONTHLY"
        QUARTERLY = "QUARTERLY"
        SEMI_ANNUAL = "SEMI_ANNUAL"
        ANNUAL = "ANNUAL"

    class Status(models.TextChoices):
        UPCOMING = "UPCOMING"
        IN_PROGRESS = "IN_PROGRESS"
        SUBMITTED = "SUBMITTED"
        OVERDUE = "OVERDUE"
        WAIVED = "WAIVED"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="obligations")
    regulator = models.CharField(max_length=80, help_text="e.g. IRA, CMA, CBK, RBA, ODPC, KRA")
    title = models.CharField(max_length=255)
    legal_reference = models.CharField(max_length=255, blank=True, help_text="Act / regulation / guideline section")
    frequency = models.CharField(max_length=12, choices=Frequency.choices, default=Frequency.QUARTERLY)
    due_date = models.DateField(db_index=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    oversight_board = models.ForeignKey(Board, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.UPCOMING)
    submitted_on = models.DateField(null=True, blank=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    # When it was marked submitted (MC10 check starts; MC-R8 waiting time). submitted_on is the regulator date.
    submitted_at = models.DateTimeField(null=True, blank=True)
    evidence = models.ForeignKey("documents.Document", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    evidence_note = models.CharField(max_length=500, blank=True, help_text="e.g. regulator portal acknowledgement number")
    # MC10 / W7 step 5: a company secretary or the Head of Risk and Compliance (never the submitter
    # or the owner) confirms the evidence.
    # Status stays SUBMITTED; confirmation is recorded alongside it.
    evidence_confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    evidence_confirmed_at = models.DateTimeField(null=True, blank=True)
    penalty_note = models.CharField(max_length=255, blank=True)
    # M08-R2: the occurrence this one was generated from (one-to-one keeps generation idempotent).
    previous = models.OneToOneField("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="next_occurrence")

    CLOSED_STATUSES = ("SUBMITTED", "WAIVED")

    class Meta:
        ordering = ["due_date"]


class Policy(BoardApprovalLink, TimeStampedModel):
    """Board-approved policy register with review cycle.

    MC14: the APPROVED status is set only by the company secretary against a passed resolution.
    """

    class Status(models.TextChoices):
        DRAFT = "DRAFT"
        APPROVED = "APPROVED"
        UNDER_REVIEW = "UNDER_REVIEW"
        RETIRED = "RETIRED"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="policies")
    title = models.CharField(max_length=255)
    code = models.CharField(max_length=40, blank=True, help_text="e.g. POL-RSK-001")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    approving_board = models.ForeignKey(Board, null=True, on_delete=models.SET_NULL, related_name="+")
    version = models.CharField(max_length=20, default="1.0")
    status = models.CharField(max_length=14, choices=Status.choices, default=Status.DRAFT)
    approved_on = models.DateField(null=True, blank=True)
    next_review_on = models.DateField(null=True, blank=True)
    requires_attestation = models.BooleanField(default=False)
    document = models.ForeignKey("documents.Document", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["title"]
        verbose_name_plural = "policies"


class PolicyAttestation(models.Model):
    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="attestations")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    policy_version = models.CharField(max_length=20)
    attested_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("policy", "user", "policy_version")]


class ConflictDeclaration(TimeStampedModel):
    """Declarations of interest - annual and per agenda item."""

    class Kind(models.TextChoices):
        ANNUAL = "ANNUAL", "Annual general declaration"
        AGENDA_ITEM = "AGENDA_ITEM", "Specific agenda item"
        AD_HOC = "AD_HOC", "Ad-hoc"

    class Nature(models.TextChoices):
        FINANCIAL = "FINANCIAL", "Financial interest"
        DIRECTORSHIP = "DIRECTORSHIP", "Other directorship"
        RELATED_PARTY = "RELATED_PARTY", "Related party / family"
        CLIENT_OR_INTERMEDIARY = "CLIENT_OR_INTERMEDIARY", "Client, broker, reinsurer or service provider"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        DECLARED = "DECLARED"
        NOTED = "NOTED", "Noted - may participate"
        RECUSED = "RECUSED", "Recused from item"
        CLEARED = "CLEARED", "No longer applicable"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conflict_declarations")
    board = models.ForeignKey(Board, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    agenda_item = models.ForeignKey("meetings.AgendaItem", null=True, blank=True, on_delete=models.CASCADE, related_name="conflicts")
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.AD_HOC)
    nature = models.CharField(max_length=24, choices=Nature.choices, default=Nature.OTHER)
    counterparty = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DECLARED)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    period_year = models.PositiveSmallIntegerField(null=True, blank=True)


class GiftRegisterEntry(TimeStampedModel):
    class Direction(models.TextChoices):
        RECEIVED = "RECEIVED"
        GIVEN = "GIVEN"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    direction = models.CharField(max_length=8, choices=Direction.choices, default=Direction.RECEIVED)
    counterparty = models.CharField(max_length=255)
    description = models.CharField(max_length=500)
    value = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    date = models.DateField()
    # MC11: decided by the company secretary (role or Group Company Secretary), never the recipient.
    # Null = awaiting decision.
    accepted = models.BooleanField(null=True, blank=True, default=None)
    decided_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")


class TrainingRecord(TimeStampedModel):
    """Director development / CPD hours (governance codes require ongoing training)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="training_records")
    title = models.CharField(max_length=255)
    provider = models.CharField(max_length=255, blank=True)
    topic = models.CharField(max_length=80, blank=True, help_text="e.g. IFRS 17, cyber, AML/CFT, ESG")
    hours = models.DecimalField(max_digits=5, decimal_places=1)
    completed_on = models.DateField()
    certificate = models.ForeignKey("documents.Document", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    # MC12: the director records it (unverified); the company secretary - never the director - verifies.
    # Any edit by the director restarts the check (MC-R5).
    verified = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(default=timezone.now)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    verified_at = models.DateTimeField(null=True, blank=True)
    rejected_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=500, blank=True)

    EDITABLE_FIELDS = ("title", "provider", "topic", "hours", "completed_on")

    @property
    def verification_status(self) -> str:
        if self.verified:
            return "VERIFIED"
        return "REJECTED" if self.rejected_at else "PENDING"

    def restart_check(self) -> None:
        self.verified, self.submitted_at = False, timezone.now()
        self.verified_by = self.verified_at = None
        self.rejected_by = self.rejected_at = None
        self.rejection_reason = ""


class FitAndProperAssessment(TimeStampedModel):
    """Regulator fit-and-proper status for directors and key persons."""

    class Status(models.TextChoices):
        PENDING = "PENDING"
        SUBMITTED = "SUBMITTED"
        APPROVED = "APPROVED"
        REJECTED = "REJECTED"
        EXPIRED = "EXPIRED"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="fit_and_proper")
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    regulator = models.CharField(max_length=80, default="IRA")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    submitted_on = models.DateField(null=True, blank=True)
    approved_on = models.DateField(null=True, blank=True)
    next_due_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
