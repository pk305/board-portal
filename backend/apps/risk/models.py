"""Enterprise risk (ISO 31000), capital position and reinsurance placements (document 02, M07)."""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.entities.models import Entity

SCORE = [MinValueValidator(1), MaxValueValidator(5)]


class ConfirmableFigure(models.Model):
    """MC13: a figure recorded by one executive and confirmed by a second (CFO or CRO).

    Until confirmed the figure is a draft and is marked so on every board screen.
    Recording new values (after confirmation, while pending or after a rejection)
    restarts the check (MC-R5).
    """

    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    recorded_at = models.DateTimeField(default=timezone.now)
    confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    confirmed_at = models.DateTimeField(null=True, blank=True)
    rejected_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        abstract = True

    @property
    def confirmed(self) -> bool:
        return self.confirmed_at is not None

    @property
    def confirmation_status(self) -> str:
        """DRAFT (awaiting confirmation), REJECTED (returned to the maker) or CONFIRMED."""
        if self.confirmed_at:
            return "CONFIRMED"
        return "REJECTED" if self.rejected_at else "DRAFT"

    def restart_check(self, recorder) -> None:
        self.recorded_by, self.recorded_at = recorder, timezone.now()
        self.confirmed_by = self.confirmed_at = None
        self.rejected_by = self.rejected_at = None
        self.rejection_reason = ""


class BoardApprovalLink(models.Model):
    """MC14: board approval recorded only against a passed resolution, set by the company secretary.

    The owner (maker) proposes the approval by linking the resolution; a company secretary who
    is neither the owner nor the proposer sets it.
    """

    approving_resolution = models.ForeignKey("resolutions.Resolution", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approval_proposed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approval_proposed_at = models.DateTimeField(null=True, blank=True)
    board_approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    board_approved_at = models.DateTimeField(null=True, blank=True)
    approval_rejected_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approval_rejected_at = models.DateTimeField(null=True, blank=True)
    approval_rejection_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        abstract = True

    @property
    def approval_pending(self) -> bool:
        return self.approval_proposed_at is not None and self.board_approved_at is None


class Risk(TimeStampedModel):
    class Category(models.TextChoices):
        STRATEGIC = "STRATEGIC", "Strategic"
        OPERATIONAL = "OPERATIONAL", "Operational"
        PROFESSIONAL_LIABILITY = "PROFESSIONAL_LIABILITY", "Professional liability (errors & omissions)"
        COUNTERPARTY = "COUNTERPARTY", "Insurer / reinsurer counterparty security"
        CLIENT_MONEY = "CLIENT_MONEY", "Client money and premium handling"
        MARKET = "MARKET", "Market / investment"
        CREDIT = "CREDIT", "Credit"
        LIQUIDITY = "LIQUIDITY", "Liquidity"
        CYBER = "CYBER", "Cyber & information security"
        COMPLIANCE = "COMPLIANCE", "Regulatory & compliance"
        AML_CFT = "AML_CFT", "AML / CFT / fraud"
        REPUTATIONAL = "REPUTATIONAL", "Reputational"
        CLIMATE_ESG = "CLIMATE_ESG", "Climate & ESG"

    class Treatment(models.TextChoices):
        AVOID = "AVOID"
        REDUCE = "REDUCE"
        TRANSFER = "TRANSFER", "Transfer (incl. insurance)"
        ACCEPT = "ACCEPT"

    class Appetite(models.TextChoices):
        AVERSE = "AVERSE"
        MINIMAL = "MINIMAL"
        CAUTIOUS = "CAUTIOUS"
        OPEN = "OPEN"

    class Status(models.TextChoices):
        OPEN = "OPEN"
        MONITORING = "MONITORING"
        CLOSED = "CLOSED"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="risks")
    code = models.CharField(max_length=20)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=28, choices=Category.choices)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="owned_risks")
    inherent_likelihood = models.PositiveSmallIntegerField(validators=SCORE, default=3)
    inherent_impact = models.PositiveSmallIntegerField(validators=SCORE, default=3)
    residual_likelihood = models.PositiveSmallIntegerField(validators=SCORE, default=2)
    residual_impact = models.PositiveSmallIntegerField(validators=SCORE, default=2)
    appetite = models.CharField(max_length=10, choices=Appetite.choices, default=Appetite.CAUTIOUS)
    treatment = models.CharField(max_length=10, choices=Treatment.choices, default=Treatment.REDUCE)
    controls = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    last_reviewed_on = models.DateField(null=True, blank=True)
    next_review_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["code"]
        unique_together = [("entity", "code")]

    @property
    def inherent_score(self) -> int:
        return self.inherent_likelihood * self.inherent_impact

    @property
    def residual_score(self) -> int:
        return self.residual_likelihood * self.residual_impact

    @property
    def rating(self) -> str:
        s = self.residual_score
        return "CRITICAL" if s >= 15 else "HIGH" if s >= 10 else "MEDIUM" if s >= 5 else "LOW"


class KeyRiskIndicator(TimeStampedModel):
    class Direction(models.TextChoices):
        HIGHER_IS_WORSE = "HIGHER_IS_WORSE"
        LOWER_IS_WORSE = "LOWER_IS_WORSE"

    risk = models.ForeignKey(Risk, on_delete=models.CASCADE, related_name="kris")
    name = models.CharField(max_length=200, help_text="e.g. Capital headroom, Client money reconciliation breaks")
    unit = models.CharField(max_length=20, default="%")
    amber_threshold = models.DecimalField(max_digits=14, decimal_places=2)
    red_threshold = models.DecimalField(max_digits=14, decimal_places=2)
    direction = models.CharField(max_length=16, choices=Direction.choices, default=Direction.HIGHER_IS_WORSE)

    def rag(self, value: Decimal) -> str:
        if self.direction == self.Direction.HIGHER_IS_WORSE:
            return "RED" if value >= self.red_threshold else "AMBER" if value >= self.amber_threshold else "GREEN"
        return "RED" if value <= self.red_threshold else "AMBER" if value <= self.amber_threshold else "GREEN"


class KriReading(ConfirmableFigure):
    kri = models.ForeignKey(KeyRiskIndicator, on_delete=models.CASCADE, related_name="readings")
    period_end = models.DateField()
    value = models.DecimalField(max_digits=14, decimal_places=2)
    commentary = models.TextField(blank=True)
    # Decision 14 Dec 2026: rated against the thresholds in force when recorded; later threshold edits don't re-rate history.
    rag = models.CharField(max_length=5, blank=True)

    FIGURE_FIELDS = ("value", "commentary")

    def restart_check(self, recorder) -> None:
        super().restart_check(recorder)
        self.rag = self.kri.rag(self.value)

    def save(self, *args, **kwargs):
        if not self.rag:
            self.rag = self.kri.rag(self.value)
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["-period_end"]
        unique_together = [("kri", "period_end")]


class CapitalPosition(ConfirmableFigure, TimeStampedModel):
    """An entity's capital against its regulator's requirement for one period (M07-R4).

    The measure and minimum per entity are set under decision D1 (IRA for the brokers,
    CMA for Acentria Investments).
    """

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="capital_positions")
    period_end = models.DateField()
    measure = models.CharField(max_length=120, default="Minimum capital", help_text="e.g. IRA minimum capital, CMA liquid capital")
    currency = models.CharField(max_length=3, default="KES")
    available_capital = models.DecimalField(max_digits=18, decimal_places=2)
    required_capital = models.DecimalField(max_digits=18, decimal_places=2, help_text="Regulatory requirement")
    minimum_ratio_percent = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("100"))
    commentary = models.TextField(blank=True)

    FIGURE_FIELDS = ("measure", "currency", "available_capital", "required_capital", "minimum_ratio_percent", "commentary")

    class Meta:
        ordering = ["-period_end"]
        unique_together = [("entity", "period_end")]

    @property
    def ratio_percent(self) -> Decimal:
        if not self.required_capital:
            return Decimal("0")
        return (self.available_capital / self.required_capital * 100).quantize(Decimal("0.01"))

    @property
    def compliant(self) -> bool:
        return self.ratio_percent >= self.minimum_ratio_percent


class ReinsurancePlacement(BoardApprovalLink, TimeStampedModel):
    """A reinsurance placement arranged for a client by the reinsurance broker (M07)."""

    class PlacementType(models.TextChoices):
        QUOTA_SHARE = "QUOTA_SHARE", "Quota share treaty"
        SURPLUS = "SURPLUS", "Surplus treaty"
        XOL_PER_RISK = "XOL_PER_RISK", "Excess of loss - per risk"
        CAT_XOL = "CAT_XOL", "Catastrophe excess of loss"
        STOP_LOSS = "STOP_LOSS", "Stop loss / aggregate"
        FACULTATIVE = "FACULTATIVE", "Facultative"

    class Status(models.TextChoices):
        PROPOSED = "PROPOSED"
        BOARD_APPROVED = "BOARD_APPROVED"
        BOUND = "BOUND"
        EXPIRED = "EXPIRED"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="placements")
    client = models.CharField(max_length=200, help_text="The insurer or company the placement is arranged for")
    name = models.CharField(max_length=200)
    placement_type = models.CharField(max_length=16, choices=PlacementType.choices)
    line_of_business = models.CharField(max_length=120, help_text="e.g. Fire & engineering, Motor, Marine, Life")
    inception_date = models.DateField()
    expiry_date = models.DateField()
    currency = models.CharField(max_length=3, default="KES")
    retention = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    limit = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    premium = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    lead_reinsurer = models.CharField(max_length=200, blank=True)
    lead_security_rating = models.CharField(max_length=20, blank=True, help_text="e.g. AM Best A-, S&P A")
    placed_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("100"), help_text="Share placed")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PROPOSED)
    contract = models.ForeignKey("documents.Document", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-inception_date", "name"]
