from datetime import date
from decimal import Decimal

import strawberry
import strawberry_django
from django.db.models import Prefetch
from django.utils import timezone
from strawberry import auto
from strawberry.types import Info

from apps.accounts.models import User
from apps.accounts.types import UserType
from apps.audit.services import log_event
from django.core.exceptions import ValidationError

from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.permissions import IsAuthenticated, Role, get_user
from apps.core.types import check_choice
from apps.entities.models import Entity
from apps.entities.types import EntityType

from apps.entities.access import visible_boards

from . import services
from .models import CapitalPosition, KeyRiskIndicator, KriReading, ReinsurancePlacement, Risk

RISK_EDITORS = Role.ADMINS | {Role.EXECUTIVE}
BOARD_READERS = {Role.SUPER_ADMIN, Role.COMPANY_SECRETARY, Role.CHAIR, Role.DIRECTOR, Role.EXECUTIVE, Role.AUDITOR}


def _reader(info):
    user = get_user(info)
    if user.role not in BOARD_READERS:
        raise PermissionDenied()
    return user


def _entity_scope(qs, user, field="entity_id"):
    """Shared rule S1: board members see the entities of the boards they sit on.

    The roles that maintain risk data (M07) and auditors see every entity.
    """
    if user.role in RISK_EDITORS or user.role == Role.AUDITOR:
        return qs
    return qs.filter(**{f"{field}__in": visible_boards(user).values("entity_id")})


def _me(info):
    return info.context.request.user


def _editor(info):
    user = get_user(info)
    if user.role not in RISK_EDITORS:
        raise PermissionDenied()
    return user


# Roles that may own a risk: people with M07 access, excluding auditors (independence)
# and observers (no access to M07).
OWNER_ROLES = BOARD_READERS - {Role.AUDITOR}


def _get(model_or_qs, pk, label: str):
    qs = model_or_qs.objects.all() if isinstance(model_or_qs, type) else model_or_qs
    try:
        obj = qs.filter(pk=pk).first() if pk else None
    except (ValueError, ValidationError):  # malformed id
        obj = None
    if obj is None:
        raise ValidationFailed(f"No {label} with that id.")
    return obj


def _check_entity(entity_id) -> None:
    try:
        ok = Entity.objects.filter(pk=entity_id, is_active=True).exists()
    except (ValueError, ValidationError):
        ok = False
    if not ok:
        raise ValidationFailed("Choose an active entity.")


def _check_currency(code: str) -> str:
    if len(code or "") != 3 or not code.isalpha():
        raise ValidationFailed("Currency must be an ISO 4217 code.")
    return code.upper()


def _full_clean(obj, exclude=None) -> None:
    try:
        obj.full_clean(exclude=exclude)
    except ValidationError as exc:
        raise ValidationFailed("; ".join(exc.messages)) from exc


@strawberry_django.type(KriReading)
class KriReadingType:
    id: auto
    period_end: auto
    value: auto
    commentary: auto
    recorded_at: auto
    confirmed_at: auto
    rejected_at: auto
    rejection_reason: auto
    recorded_by: UserType | None
    confirmed_by: UserType | None
    rejected_by: UserType | None

    @strawberry_django.field
    def confirmed(self, root: KriReading) -> bool:
        return root.confirmed

    @strawberry_django.field(description="DRAFT (awaiting confirmation), REJECTED (returned to the maker) or CONFIRMED")
    def confirmation_status(self, root: KriReading) -> str:
        return root.confirmation_status

    @strawberry_django.field
    def rag(self, root: KriReading) -> str:
        return root.rag or root.kri.rag(root.value)

    @strawberry_django.field
    def can_confirm(self, root: KriReading, info: Info) -> bool:
        return services.can_check_figure(_me(info), root)

    @strawberry_django.field
    def can_reject(self, root: KriReading, info: Info) -> bool:
        return services.can_check_figure(_me(info), root)


# Readings prefetched per indicator on list queries (the screen shows the last few).
PREFETCHED_READINGS = 8
_FIGURE_USERS = ("recorded_by", "confirmed_by", "rejected_by")


def _prefetched_readings(root: KeyRiskIndicator) -> list[KriReading] | None:
    """The newest PREFETCHED_READINGS readings when the list query prefetched them, else None."""
    return getattr(root, "recent_readings", None)


def _latest_reading(root: KeyRiskIndicator) -> KriReading | None:
    cached = _prefetched_readings(root)
    if cached is not None:
        return cached[0] if cached else None
    return root.readings.first()


@strawberry_django.type(KeyRiskIndicator)
class KriType:
    id: auto
    name: auto
    unit: auto
    amber_threshold: auto
    red_threshold: auto
    direction: auto

    @strawberry_django.field
    def readings(self, root: KeyRiskIndicator, last: int = 8) -> list[KriReadingType]:
        cached = _prefetched_readings(root)
        if cached is not None and 0 <= last <= PREFETCHED_READINGS:
            return cached[:last]
        return list(root.readings.all()[:last])

    @strawberry_django.field(description="RAG of the latest reading, draft or confirmed (see latestConfirmed)")
    def latest_rag(self, root: KeyRiskIndicator) -> str | None:
        r = _latest_reading(root)
        return (r.rag or root.rag(r.value)) if r else None

    @strawberry_django.field(description="MC13: whether the latest reading is confirmed; null when there is none")
    def latest_confirmed(self, root: KeyRiskIndicator) -> bool | None:
        r = _latest_reading(root)
        return r.confirmed if r else None


@strawberry_django.type(Risk)
class RiskType:
    id: auto
    code: auto
    title: auto
    description: auto
    category: auto
    inherent_likelihood: auto
    inherent_impact: auto
    residual_likelihood: auto
    residual_impact: auto
    appetite: auto
    treatment: auto
    controls: auto
    status: auto
    last_reviewed_on: auto
    next_review_on: auto
    entity: EntityType
    owner: UserType | None
    kris: list[KriType]

    @strawberry_django.field
    def inherent_score(self, root: Risk) -> int:
        return root.inherent_score

    @strawberry_django.field
    def residual_score(self, root: Risk) -> int:
        return root.residual_score

    @strawberry_django.field
    def rating(self, root: Risk) -> str:
        return root.rating


@strawberry_django.type(CapitalPosition)
class CapitalPositionType:
    id: auto
    period_end: auto
    measure: auto
    currency: auto
    available_capital: auto
    required_capital: auto
    minimum_ratio_percent: auto
    commentary: auto
    entity: EntityType
    recorded_at: auto
    confirmed_at: auto
    rejected_at: auto
    rejection_reason: auto
    recorded_by: UserType | None
    confirmed_by: UserType | None
    rejected_by: UserType | None

    @strawberry_django.field
    def ratio_percent(self, root: CapitalPosition) -> Decimal:
        return root.ratio_percent

    @strawberry_django.field
    def compliant(self, root: CapitalPosition) -> bool:
        return root.compliant

    @strawberry_django.field
    def confirmed(self, root: CapitalPosition) -> bool:
        return root.confirmed

    @strawberry_django.field(description="DRAFT (awaiting confirmation), REJECTED (returned to the maker) or CONFIRMED")
    def confirmation_status(self, root: CapitalPosition) -> str:
        return root.confirmation_status

    @strawberry_django.field
    def can_confirm(self, root: CapitalPosition, info: Info) -> bool:
        return services.can_check_figure(_me(info), root)

    @strawberry_django.field
    def can_reject(self, root: CapitalPosition, info: Info) -> bool:
        return services.can_check_figure(_me(info), root)


@strawberry_django.type(ReinsurancePlacement)
class ReinsurancePlacementType:
    id: auto
    client: auto
    name: auto
    placement_type: auto
    line_of_business: auto
    inception_date: auto
    expiry_date: auto
    currency: auto
    retention: auto
    limit: auto
    premium: auto
    lead_reinsurer: auto
    lead_security_rating: auto
    placed_percent: auto
    status: auto
    entity: EntityType
    approval_proposed_at: auto
    board_approved_at: auto
    approval_rejected_at: auto
    approval_rejection_reason: auto
    approval_proposed_by: UserType | None
    board_approved_by: UserType | None
    approval_rejected_by: UserType | None

    @strawberry_django.field
    def days_to_expiry(self, root: ReinsurancePlacement) -> int:
        return (root.expiry_date - timezone.localdate()).days

    @strawberry_django.field
    def approving_resolution_reference(self, root: ReinsurancePlacement) -> str | None:
        return root.approving_resolution.reference if root.approving_resolution_id else None

    @strawberry_django.field(description="MC14: NONE, AWAITING_APPROVAL, RETURNED or APPROVED")
    def board_approval_status(self, root: ReinsurancePlacement) -> str:
        return approval_status(root)

    @strawberry_django.field
    def can_propose_approval(self, root: ReinsurancePlacement, info: Info) -> bool:
        user = _me(info)
        return user.role in RISK_EDITORS and root.board_approved_at is None and not (
            root.approval_pending and root.approval_rejected_at is None)

    @strawberry_django.field
    def can_approve(self, root: ReinsurancePlacement, info: Info) -> bool:
        return services.can_set_board_approval(_me(info), root)

    @strawberry_django.field
    def can_reject_approval(self, root: ReinsurancePlacement, info: Info) -> bool:
        return services.can_set_board_approval(_me(info), root)


def approval_status(obj) -> str:
    if obj.board_approved_at:
        return "APPROVED"
    if obj.approval_rejected_at:
        return "RETURNED"
    return "AWAITING_APPROVAL" if obj.approval_proposed_at else "NONE"


def resolution_by_reference(reference: str):
    from apps.resolutions.models import Resolution

    r = Resolution.objects.select_related("board").filter(reference__iexact=(reference or "").strip()).first()
    if r is None:
        raise ValidationFailed("No resolution with that reference.")
    return r


@strawberry.type
class HeatmapCell:
    likelihood: int
    impact: int
    count: int


@strawberry.input
class RiskInput:
    entity_id: strawberry.ID
    code: str
    title: str
    category: str
    description: str = ""
    owner_id: strawberry.ID | None = None
    inherent_likelihood: int = 3
    inherent_impact: int = 3
    residual_likelihood: int = 2
    residual_impact: int = 2
    appetite: str = "CAUTIOUS"
    treatment: str = "REDUCE"
    controls: str = ""
    next_review_on: date | None = None
    status: str | None = strawberry.field(default=None, description="OPEN, MONITORING or CLOSED; omitted keeps the current status (OPEN when new)")


@strawberry.input
class KriInput:
    name: str
    amber_threshold: Decimal
    red_threshold: Decimal
    unit: str = "%"
    direction: str = "HIGHER_IS_WORSE"


@strawberry.input
class CapitalInput:
    entity_id: strawberry.ID
    period_end: date
    available_capital: Decimal
    required_capital: Decimal
    measure: str = "Minimum capital"
    minimum_ratio_percent: Decimal = Decimal("100")
    currency: str = "KES"
    commentary: str = ""


@strawberry.input
class PlacementInput:
    entity_id: strawberry.ID
    client: str
    name: str
    placement_type: str
    line_of_business: str
    inception_date: date
    expiry_date: date
    currency: str = "KES"
    retention: Decimal | None = None
    limit: Decimal | None = None
    premium: Decimal | None = None
    lead_reinsurer: str = ""
    lead_security_rating: str = ""
    placed_percent: Decimal = Decimal("100")
    status: str | None = strawberry.field(
        default=None, description="PROPOSED, BOUND or EXPIRED; BOARD_APPROVED is set only through MC14. Omitted keeps the current status")


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def risks(self, info: Info, entity_id: strawberry.ID | None = None, category: str | None = None,
              status: str | None = "OPEN") -> list[RiskType]:
        user = _reader(info)
        # Indicators and their latest readings in two queries for the whole register (no N+1).
        readings = Prefetch("readings", to_attr="recent_readings",
                            queryset=KriReading.objects.select_related(*_FIGURE_USERS)[:PREFETCHED_READINGS])
        kris = Prefetch("kris", queryset=KeyRiskIndicator.objects.prefetch_related(readings))
        qs = _entity_scope(Risk.objects.select_related("entity", "owner").prefetch_related(kris), user)
        if entity_id:
            qs = qs.filter(entity_id=entity_id)
        if category:
            qs = qs.filter(category=category)
        if status:
            qs = qs.filter(status=status)
        return list(qs)

    @strawberry.field(permission_classes=[IsAuthenticated],
                      description="People who may own a risk, for the risk maintainers' owner picker")
    def risk_owner_options(self, info: Info) -> list[UserType]:
        _editor(info)
        return list(User.objects.filter(is_active=True, role__in=OWNER_ROLES).order_by("first_name", "last_name"))

    @strawberry.field(permission_classes=[IsAuthenticated])
    def risk_heatmap(self, info: Info, entity_id: strawberry.ID | None = None, residual: bool = True) -> list[HeatmapCell]:
        user = _reader(info)
        qs = _entity_scope(Risk.objects.exclude(status=Risk.Status.CLOSED), user)
        if entity_id:
            qs = qs.filter(entity_id=entity_id)
        grid: dict[tuple[int, int], int] = {}
        for r in qs:
            key = (r.residual_likelihood, r.residual_impact) if residual else (r.inherent_likelihood, r.inherent_impact)
            grid[key] = grid.get(key, 0) + 1
        return [HeatmapCell(likelihood=lk, impact=im, count=grid.get((lk, im), 0)) for lk in range(1, 6) for im in range(1, 6)]

    @strawberry.field(permission_classes=[IsAuthenticated])
    def capital_positions(self, info: Info, entity_id: strawberry.ID | None = None, last: int = 8) -> list[CapitalPositionType]:
        user = _reader(info)
        qs = _entity_scope(CapitalPosition.objects.select_related("entity", *_FIGURE_USERS), user)
        if entity_id:
            qs = qs.filter(entity_id=entity_id)
        return list(qs[: last * 10])

    @strawberry.field(permission_classes=[IsAuthenticated])
    def reinsurance_placements(self, info: Info, entity_id: strawberry.ID | None = None,
                               active_only: bool = True) -> list[ReinsurancePlacementType]:
        user = _reader(info)
        qs = _entity_scope(ReinsurancePlacement.objects.select_related(
            "entity", "approving_resolution", "approval_proposed_by", "board_approved_by", "approval_rejected_by"), user)
        if entity_id:
            qs = qs.filter(entity_id=entity_id)
        if active_only:
            qs = qs.filter(expiry_date__gte=timezone.localdate())
        return list(qs)


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def upsert_risk(self, info: Info, data: RiskInput, id: strawberry.ID | None = None) -> RiskType:
        user = _editor(info)
        check_choice(data.category, Risk.Category, "category")
        check_choice(data.treatment, Risk.Treatment, "treatment")
        check_choice(data.appetite, Risk.Appetite, "appetite")
        check_choice(data.status, Risk.Status, "status")
        _check_entity(data.entity_id)
        if not data.owner_id:
            raise ValidationFailed("Choose a risk owner.")  # Risk.owner is required (blank=False)
        _get(User.objects.filter(is_active=True, role__in=OWNER_ROLES), data.owner_id,
             "active executive, director, chair or administrator who can own a risk")
        v = strawberry.asdict(data)
        if v["status"] is None:
            v.pop("status")
        v["code"], v["title"] = v["code"].strip(), v["title"].strip()
        risk = _get(Risk, id, "risk") if id else Risk(created_by=user)
        previous = None if risk._state.adding else {k: str(getattr(risk, k)) for k in v}
        for k, val in v.items():
            setattr(risk, k, val)
        risk.last_reviewed_on = timezone.localdate()
        _full_clean(risk)  # M07-R1 1-5 scale; M07-R5 code unique within the entity
        risk.save()
        log_event("RISK_SAVED", actor=user, obj=risk, metadata={
            "code": risk.code, "created": previous is None, "residual": risk.residual_score, "rating": risk.rating,
            "changed": sorted(k for k in v if previous and previous[k] != str(getattr(risk, k)))})
        return risk

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def upsert_kri(self, info: Info, data: KriInput, risk_id: strawberry.ID | None = None,
                   id: strawberry.ID | None = None) -> KriType:
        """Define or edit a key risk indicator on a risk (M07). Give riskId to create, id to edit."""
        user = _editor(info)
        check_choice(data.direction, KeyRiskIndicator.Direction, "direction")
        name, unit = data.name.strip(), data.unit.strip()
        if not name:
            raise ValidationFailed("Give the indicator a name.")
        # M07-R3: amber is crossed before red in the indicator's direction.
        if data.direction == KeyRiskIndicator.Direction.HIGHER_IS_WORSE and data.red_threshold < data.amber_threshold:
            raise ValidationFailed("When higher is worse, the red threshold must be at or above the amber threshold.")
        if data.direction == KeyRiskIndicator.Direction.LOWER_IS_WORSE and data.red_threshold > data.amber_threshold:
            raise ValidationFailed("When lower is worse, the red threshold must be at or below the amber threshold.")
        if id:
            kri = _get(KeyRiskIndicator, id, "indicator")
        else:
            risk = _get(Risk, risk_id, "risk")
            kri = KeyRiskIndicator(risk=risk, created_by=user)
        values = {"name": name, "unit": unit, "amber_threshold": data.amber_threshold,
                  "red_threshold": data.red_threshold, "direction": data.direction}
        previous = None if kri._state.adding else {k: str(getattr(kri, k)) for k in values}
        for k, val in values.items():
            setattr(kri, k, val)
        _full_clean(kri)
        kri.save()
        log_event("KRI_SAVED", actor=user, obj=kri, metadata={
            "risk": kri.risk.code, "created": previous is None, "previous": previous,
            "new": {k: str(val) for k, val in values.items()}})
        return kri

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def record_kri(self, info: Info, kri_id: strawberry.ID, period_end: date, value: Decimal, commentary: str = "") -> KriType:
        """MC13: recorded as a draft; a second executive (CFO or CRO) confirms it."""
        user = _editor(info)
        kri = _get(KeyRiskIndicator, kri_id, "indicator")
        reading = KriReading.objects.filter(kri=kri, period_end=period_end).first() or KriReading(kri=kri, period_end=period_end)
        services.record_figure(reading, user, {"value": value, "commentary": commentary}, "KRI_RECORDED")
        return kri

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def confirm_kri_reading(self, info: Info, id: strawberry.ID) -> KriReadingType:
        user = get_user(info)
        return services.confirm_figure(KriReading.objects.select_related("kri").get(pk=id), user, "KRI_READING_CONFIRMED")

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def reject_kri_reading(self, info: Info, id: strawberry.ID, reason: str) -> KriReadingType:
        user = get_user(info)
        return services.reject_figure(KriReading.objects.select_related("kri").get(pk=id), user, reason, "KRI_READING_REJECTED")

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def record_capital_position(self, info: Info, data: CapitalInput) -> CapitalPositionType:
        """MC13: recorded as a draft; a second executive (CFO or CRO) confirms it."""
        user = _editor(info)
        v = strawberry.asdict(data)
        entity_id, period_end = v.pop("entity_id"), v.pop("period_end")
        _check_entity(entity_id)
        v["currency"] = _check_currency(v["currency"])
        if v["required_capital"] <= 0:
            raise ValidationFailed("Required capital must be more than zero (M07-R4 divides by it).")
        if v["minimum_ratio_percent"] <= 0:
            raise ValidationFailed("The minimum ratio must be more than zero.")
        cap = (CapitalPosition.objects.filter(entity_id=entity_id, period_end=period_end).first()
               or CapitalPosition(entity_id=entity_id, period_end=period_end, created_by=user))
        services.record_figure(cap, user, v, "CAPITAL_POSITION_RECORDED")
        return cap

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def confirm_capital_position(self, info: Info, id: strawberry.ID) -> CapitalPositionType:
        user = get_user(info)
        return services.confirm_figure(CapitalPosition.objects.get(pk=id), user, "CAPITAL_POSITION_CONFIRMED")

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def reject_capital_position(self, info: Info, id: strawberry.ID, reason: str) -> CapitalPositionType:
        user = get_user(info)
        return services.reject_figure(CapitalPosition.objects.get(pk=id), user, reason, "CAPITAL_POSITION_REJECTED")

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def upsert_placement(self, info: Info, data: PlacementInput, id: strawberry.ID | None = None) -> ReinsurancePlacementType:
        user = _editor(info)
        check_choice(data.placement_type, ReinsurancePlacement.PlacementType, "placement_type")
        check_choice(data.status, ReinsurancePlacement.Status, "status")
        _check_entity(data.entity_id)
        if data.expiry_date < data.inception_date:
            raise ValidationFailed("Expiry date must be on or after the inception date.")
        if not Decimal("0") < data.placed_percent <= Decimal("100"):
            raise ValidationFailed("Share placed must be more than 0% and at most 100%.")
        if any(x is not None and x < 0 for x in (data.retention, data.limit, data.premium)):
            raise ValidationFailed("Retention, limit and premium cannot be negative.")
        v = strawberry.asdict(data)
        status = v.pop("status")
        v["currency"] = _check_currency(v["currency"])
        for k in ("client", "name", "line_of_business", "lead_reinsurer", "lead_security_rating"):
            v[k] = v[k].strip()
        p = _get(ReinsurancePlacement, id, "placement") if id else ReinsurancePlacement(created_by=user)
        # MC14: board approval is recorded only by the company secretary against a passed resolution.
        if status == ReinsurancePlacement.Status.BOARD_APPROVED and p.status != status:
            raise ValidationFailed("Board approval is recorded by the company secretary against a passed resolution (MC14).")
        if id:
            changed = any((str(getattr(p, k)) != str(val)) if k == "entity_id" else getattr(p, k) != val
                          for k, val in v.items())
            for k, val in v.items():
                setattr(p, k, val)
            reset = changed and services.clear_board_approval(p, user)  # MC-R5
            if reset and p.status == ReinsurancePlacement.Status.BOARD_APPROVED:
                p.status = ReinsurancePlacement.Status.PROPOSED
            if status and not (reset and status == ReinsurancePlacement.Status.BOARD_APPROVED):
                p.status = status
            _full_clean(p, exclude=["contract", "approving_resolution"])
            p.save()
            if reset:
                log_event("PLACEMENT_APPROVAL_RESTARTED", actor=user, obj=p,
                          metadata={"resolution": p.approving_resolution.reference if p.approving_resolution_id else None})
        else:
            for k, val in v.items():
                setattr(p, k, val)
            p.status = status or ReinsurancePlacement.Status.PROPOSED
            _full_clean(p, exclude=["contract", "approving_resolution"])
            p.save()
        log_event("PLACEMENT_SAVED", actor=user, obj=p, metadata={"name": p.name, "status": p.status, "created": not id})
        return p

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def propose_placement_approval(self, info: Info, id: strawberry.ID, resolution_reference: str) -> ReinsurancePlacementType:
        """MC14 maker step: link the passed resolution; the company secretary then sets board approval."""
        user = _editor(info)
        p = _get(ReinsurancePlacement, id, "placement")
        return services.propose_board_approval(p, user, resolution_by_reference(resolution_reference),
                                               entity_id=p.entity_id, event="PLACEMENT_APPROVAL_PROPOSED")

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def approve_placement(self, info: Info, id: strawberry.ID) -> ReinsurancePlacementType:
        """MC14 checker step: the company secretary marks the placement board-approved."""
        user = get_user(info)
        p = ReinsurancePlacement.objects.select_related("approving_resolution__board").get(pk=id)
        return services.set_board_approval(p, user, entity_id=p.entity_id, event="PLACEMENT_BOARD_APPROVED",
                                           apply={"status": ReinsurancePlacement.Status.BOARD_APPROVED})

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def reject_placement_approval(self, info: Info, id: strawberry.ID, reason: str) -> ReinsurancePlacementType:
        user = get_user(info)
        p = ReinsurancePlacement.objects.select_related("approving_resolution").get(pk=id)
        return services.reject_board_approval(p, user, reason, "PLACEMENT_APPROVAL_REJECTED")
