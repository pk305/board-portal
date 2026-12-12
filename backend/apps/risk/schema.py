from datetime import date
from decimal import Decimal

import strawberry
import strawberry_django
from django.utils import timezone
from strawberry import auto
from strawberry.types import Info

from apps.accounts.types import UserType
from apps.audit.services import log_event
from django.core.exceptions import ValidationError

from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.permissions import IsAuthenticated, Role, get_user
from apps.core.types import check_choice
from apps.entities.types import EntityType

from apps.entities.access import visible_boards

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


@strawberry_django.type(KriReading)
class KriReadingType:
    id: auto
    period_end: auto
    value: auto
    commentary: auto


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
        return list(root.readings.all()[:last])

    @strawberry_django.field
    def latest_rag(self, root: KeyRiskIndicator) -> str | None:
        r = root.readings.first()
        return root.rag(r.value) if r else None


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

    @strawberry_django.field
    def ratio_percent(self, root: CapitalPosition) -> Decimal:
        return root.ratio_percent

    @strawberry_django.field
    def compliant(self, root: CapitalPosition) -> bool:
        return root.compliant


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

    @strawberry_django.field
    def days_to_expiry(self, root: ReinsurancePlacement) -> int:
        return (root.expiry_date - timezone.localdate()).days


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


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def risks(self, info: Info, entity_id: strawberry.ID | None = None, category: str | None = None,
              status: str | None = "OPEN") -> list[RiskType]:
        user = _reader(info)
        qs = _entity_scope(Risk.objects.select_related("entity", "owner"), user)
        if entity_id:
            qs = qs.filter(entity_id=entity_id)
        if category:
            qs = qs.filter(category=category)
        if status:
            qs = qs.filter(status=status)
        return list(qs)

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
        qs = _entity_scope(CapitalPosition.objects.select_related("entity"), user)
        if entity_id:
            qs = qs.filter(entity_id=entity_id)
        return list(qs[: last * 10])

    @strawberry.field(permission_classes=[IsAuthenticated])
    def reinsurance_placements(self, info: Info, entity_id: strawberry.ID | None = None,
                               active_only: bool = True) -> list[ReinsurancePlacementType]:
        user = _reader(info)
        qs = _entity_scope(ReinsurancePlacement.objects.select_related("entity"), user)
        if entity_id:
            qs = qs.filter(entity_id=entity_id)
        if active_only:
            qs = qs.filter(expiry_date__gte=timezone.localdate())
        return list(qs)


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def upsert_risk(self, info: Info, data: RiskInput, id: strawberry.ID | None = None) -> RiskType:
        user = get_user(info)
        if user.role not in RISK_EDITORS:
            raise PermissionDenied()
        check_choice(data.category, Risk.Category, "category")
        check_choice(data.treatment, Risk.Treatment, "treatment")
        check_choice(data.appetite, Risk.Appetite, "appetite")
        v = strawberry.asdict(data)
        v["entity_id"], v["owner_id"] = v.pop("entity_id"), v.pop("owner_id")
        risk = Risk.objects.get(pk=id) if id else Risk(created_by=user)
        for k, val in v.items():
            setattr(risk, k, val)
        risk.last_reviewed_on = timezone.localdate()
        try:
            risk.full_clean()  # enforces 1-5 scoring scale
        except ValidationError as exc:
            raise ValidationFailed("; ".join(exc.messages)) from exc
        risk.save()
        log_event("RISK_SAVED", actor=user, obj=risk, metadata={"residual": risk.residual_score})
        return risk

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def record_kri(self, info: Info, kri_id: strawberry.ID, period_end: date, value: Decimal, commentary: str = "") -> KriType:
        user = get_user(info)
        if user.role not in RISK_EDITORS:
            raise PermissionDenied()
        kri = KeyRiskIndicator.objects.get(pk=kri_id)
        KriReading.objects.update_or_create(kri=kri, period_end=period_end, defaults={"value": value, "commentary": commentary})
        log_event("KRI_RECORDED", actor=user, obj=kri, metadata={"value": str(value), "rag": kri.rag(value)})
        return kri

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def record_capital_position(self, info: Info, data: CapitalInput) -> CapitalPositionType:
        user = get_user(info)
        if user.role not in RISK_EDITORS:
            raise PermissionDenied()
        v = strawberry.asdict(data)
        entity_id, period_end = v.pop("entity_id"), v.pop("period_end")
        cap, _ = CapitalPosition.objects.update_or_create(entity_id=entity_id, period_end=period_end, defaults=v)
        log_event("CAPITAL_POSITION_RECORDED", actor=user, obj=cap, metadata={"ratio": str(cap.ratio_percent)})
        return cap

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def upsert_placement(self, info: Info, data: PlacementInput, id: strawberry.ID | None = None) -> ReinsurancePlacementType:
        user = get_user(info)
        if user.role not in RISK_EDITORS:
            raise PermissionDenied()
        check_choice(data.placement_type, ReinsurancePlacement.PlacementType, "placement_type")
        if data.expiry_date < data.inception_date:
            raise ValidationFailed("Expiry date must be on or after the inception date.")
        v = strawberry.asdict(data)
        if id:
            p = ReinsurancePlacement.objects.get(pk=id)
            for k, val in v.items():
                setattr(p, k, val)
            p.save()
        else:
            p = ReinsurancePlacement.objects.create(created_by=user, **v)
        log_event("PLACEMENT_SAVED", actor=user, obj=p)
        return p
