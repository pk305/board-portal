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
        return root.kri.rag(root.value)

    @strawberry_django.field
    def can_confirm(self, root: KriReading, info: Info) -> bool:
        return services.can_check_figure(_me(info), root)

    @strawberry_django.field
    def can_reject(self, root: KriReading, info: Info) -> bool:
        return services.can_check_figure(_me(info), root)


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

    @strawberry_django.field(description="RAG of the latest reading, draft or confirmed (see latestConfirmed)")
    def latest_rag(self, root: KeyRiskIndicator) -> str | None:
        r = root.readings.first()
        return root.rag(r.value) if r else None

    @strawberry_django.field(description="MC13: whether the latest reading is confirmed; null when there is none")
    def latest_confirmed(self, root: KeyRiskIndicator) -> bool | None:
        r = root.readings.first()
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
        """MC13: recorded as a draft; a second executive (CFO or CRO) confirms it."""
        user = get_user(info)
        if user.role not in RISK_EDITORS:
            raise PermissionDenied()
        kri = KeyRiskIndicator.objects.get(pk=kri_id)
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
        user = get_user(info)
        if user.role not in RISK_EDITORS:
            raise PermissionDenied()
        v = strawberry.asdict(data)
        entity_id, period_end = v.pop("entity_id"), v.pop("period_end")
        if len(v["currency"]) != 3 or not v["currency"].isalpha():
            raise ValidationFailed("Currency must be an ISO 4217 code.")
        v["currency"] = v["currency"].upper()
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
        user = get_user(info)
        if user.role not in RISK_EDITORS:
            raise PermissionDenied()
        check_choice(data.placement_type, ReinsurancePlacement.PlacementType, "placement_type")
        if data.expiry_date < data.inception_date:
            raise ValidationFailed("Expiry date must be on or after the inception date.")
        v = strawberry.asdict(data)
        if id:
            p = ReinsurancePlacement.objects.get(pk=id)
            changed = any((str(getattr(p, k)) != str(val)) if k == "entity_id" else getattr(p, k) != val
                          for k, val in v.items())
            for k, val in v.items():
                setattr(p, k, val)
            reset = changed and services.clear_board_approval(p, user)  # MC-R5
            if reset and p.status == ReinsurancePlacement.Status.BOARD_APPROVED:
                p.status = ReinsurancePlacement.Status.PROPOSED
            p.save()
            if reset:
                log_event("PLACEMENT_APPROVAL_RESTARTED", actor=user, obj=p,
                          metadata={"resolution": p.approving_resolution.reference if p.approving_resolution_id else None})
        else:
            p = ReinsurancePlacement.objects.create(created_by=user, **v)
        log_event("PLACEMENT_SAVED", actor=user, obj=p)
        return p

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def propose_placement_approval(self, info: Info, id: strawberry.ID, resolution_reference: str) -> ReinsurancePlacementType:
        """MC14 maker step: link the passed resolution; the company secretary then sets board approval."""
        user = get_user(info)
        if user.role not in RISK_EDITORS:
            raise PermissionDenied()
        p = ReinsurancePlacement.objects.get(pk=id)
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
