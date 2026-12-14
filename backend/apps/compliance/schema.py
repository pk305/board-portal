from datetime import date, timedelta
from decimal import Decimal

import strawberry
import strawberry_django
from django.db.models import Exists, OuterRef, Q, Sum
from django.utils import timezone
from strawberry import auto
from strawberry.types import Info

from apps.accounts.types import UserType
from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.permissions import IsAdmin, IsAuthenticated, Role, get_user
from apps.core.request_cache import memo
from apps.core.types import check_choice
from apps.entities.types import EntityType

from apps.risk.schema import approval_status, resolution_by_reference
from apps.risk.services import can_set_board_approval, propose_board_approval, reject_board_approval, set_board_approval

from . import services

from .models import (
    ConflictDeclaration,
    FitAndProperAssessment,
    GiftRegisterEntry,
    Policy,
    PolicyAttestation,
    RegulatoryObligation,
    TrainingRecord,
)


# ---------------------------------------------------------------- types ----
@strawberry_django.type(RegulatoryObligation)
class RegulatoryObligationType:
    id: auto
    regulator: auto
    title: auto
    legal_reference: auto
    frequency: auto
    due_date: auto
    status: auto
    submitted_on: auto
    submitted_at: auto
    evidence_note: auto
    evidence_confirmed_at: auto
    penalty_note: auto
    entity: EntityType
    owner: UserType | None
    submitted_by: UserType | None
    evidence_confirmed_by: UserType | None

    @strawberry_django.field
    def days_to_due(self, root: RegulatoryObligation) -> int:
        return (root.due_date - timezone.localdate()).days

    @strawberry_django.field(only=["evidence_id"])
    def evidence_document_id(self, root: RegulatoryObligation) -> strawberry.ID | None:
        return strawberry.ID(str(root.evidence_id)) if root.evidence_id else None

    @strawberry_django.field(only=["oversight_board_id"])
    def oversight_board_id(self, root: RegulatoryObligation) -> strawberry.ID | None:
        return strawberry.ID(str(root.oversight_board_id)) if root.oversight_board_id else None

    @strawberry_django.field
    def oversight_board_name(self, root: RegulatoryObligation) -> str | None:
        return root.oversight_board.name if root.oversight_board_id else None

    @strawberry_django.field
    def can_submit(self, root: RegulatoryObligation, info: Info) -> bool:
        user = info.context.request.user
        return root.status != RegulatoryObligation.Status.WAIVED and root.evidence_confirmed_at is None and (
            root.owner_id == user.id or user.role in Role.ADMINS)

    @strawberry_django.field
    def can_confirm(self, root: RegulatoryObligation, info: Info) -> bool:
        return services.can_confirm_evidence(info.context.request.user, root)


@strawberry_django.type(Policy)
class PolicyType:
    id: auto
    title: auto
    code: auto
    version: auto
    status: auto
    approved_on: auto
    next_review_on: auto
    requires_attestation: auto
    entity: EntityType
    owner: UserType | None
    approval_proposed_at: auto
    board_approved_at: auto
    approval_rejected_at: auto
    approval_rejection_reason: auto
    approval_proposed_by: UserType | None
    board_approved_by: UserType | None
    approval_rejected_by: UserType | None

    @strawberry_django.field
    def approving_resolution_reference(self, root: Policy) -> str | None:
        return root.approving_resolution.reference if root.approving_resolution_id else None

    @strawberry_django.field(description="MC14: NONE, AWAITING_APPROVAL, RETURNED or APPROVED")
    def board_approval_status(self, root: Policy) -> str:
        return approval_status(root)

    @strawberry_django.field
    def can_propose_approval(self, root: Policy, info: Info) -> bool:
        return services.can_propose_policy_approval(info.context.request.user, root)

    @strawberry_django.field
    def can_approve(self, root: Policy, info: Info) -> bool:
        return can_set_board_approval(info.context.request.user, root)

    @strawberry_django.field
    def can_reject_approval(self, root: Policy, info: Info) -> bool:
        return can_set_board_approval(info.context.request.user, root)

    @strawberry_django.field
    def attested_by_me(self, root: Policy, info: Info) -> bool:
        user = info.context.request.user
        mine = memo(("my_attestations", user.pk),
                    lambda: set(PolicyAttestation.objects.filter(user=user).values_list("policy_id", "policy_version")))
        return (root.pk, root.version) in mine

    @strawberry_django.field(only=["document_id"])
    def document_id(self, root: Policy) -> strawberry.ID | None:
        return strawberry.ID(str(root.document_id)) if root.document_id else None


@strawberry_django.type(ConflictDeclaration)
class ConflictDeclarationType:
    id: auto
    kind: auto
    nature: auto
    counterparty: auto
    description: auto
    status: auto
    period_year: auto
    reviewed_at: auto
    created_at: auto
    user: UserType
    reviewed_by: UserType | None

    @strawberry_django.field(only=["agenda_item_id"])
    def agenda_item_id(self, root: ConflictDeclaration) -> strawberry.ID | None:
        return strawberry.ID(str(root.agenda_item_id)) if root.agenda_item_id else None

    @strawberry_django.field
    def can_decide(self, root: ConflictDeclaration, info: Info) -> bool:
        return services.can_decide_conflict(info.context.request.user, root)


@strawberry_django.type(GiftRegisterEntry)
class GiftRegisterEntryType:
    id: auto
    direction: auto
    counterparty: auto
    description: auto
    value: auto
    currency: auto
    date: auto
    accepted: bool | None
    decided_at: auto
    user: UserType
    approved_by: UserType | None

    @strawberry_django.field
    def can_decide(self, root: GiftRegisterEntry, info: Info) -> bool:
        return services.can_decide_gift(info.context.request.user, root)


@strawberry_django.type(TrainingRecord)
class TrainingRecordType:
    id: auto
    title: auto
    provider: auto
    topic: auto
    hours: auto
    completed_on: auto
    verified: auto
    submitted_at: auto
    verified_at: auto
    rejected_at: auto
    rejection_reason: auto
    user: UserType
    verified_by: UserType | None
    rejected_by: UserType | None

    @strawberry_django.field(description="MC12: PENDING, REJECTED (returned to the director) or VERIFIED")
    def verification_status(self, root: TrainingRecord) -> str:
        return root.verification_status

    @strawberry_django.field
    def can_edit(self, root: TrainingRecord, info: Info) -> bool:
        return root.user_id == info.context.request.user.id

    @strawberry_django.field
    def can_verify(self, root: TrainingRecord, info: Info) -> bool:
        return services.can_check_training(info.context.request.user, root)

    @strawberry_django.field
    def can_reject(self, root: TrainingRecord, info: Info) -> bool:
        return services.can_check_training(info.context.request.user, root)


@strawberry_django.type(FitAndProperAssessment)
class FitAndProperType:
    id: auto
    regulator: auto
    status: auto
    submitted_on: auto
    approved_on: auto
    next_due_on: auto
    user: UserType
    entity: EntityType

    @strawberry_django.field(only=["notes", "user_id"], description="Administrators and the person assessed only")
    def notes(self, root: FitAndProperAssessment, info: Info) -> str:
        viewer = info.context.request.user
        return root.notes if (viewer.pk == root.user_id or viewer.role in Role.ADMINS) else ""


@strawberry.input
class FitAndProperInput:
    user_id: strawberry.ID
    entity_id: strawberry.ID
    regulator: str = "IRA"
    status: str = "PENDING"
    submitted_on: date | None = None
    approved_on: date | None = None
    next_due_on: date | None = None
    notes: str = ""


def _fit_and_proper_values(data: "FitAndProperInput") -> dict:
    from apps.accounts.models import User
    from apps.entities.models import Entity

    check_choice(data.status, FitAndProperAssessment.Status, "status")
    if not User.objects.filter(pk=data.user_id, is_active=True).exists():
        raise ValidationFailed("Choose an active user.")
    if not Entity.objects.filter(pk=data.entity_id, is_active=True).exists():
        raise ValidationFailed("Choose an active entity.")
    if not data.regulator.strip():
        raise ValidationFailed("Give the regulator, e.g. IRA.")
    if data.status == FitAndProperAssessment.Status.APPROVED and not data.approved_on:
        raise ValidationFailed("Give the date the regulator approved the person.")
    if data.submitted_on and data.approved_on and data.approved_on < data.submitted_on:
        raise ValidationFailed("The approval date cannot be before the submission date.")
    v = strawberry.asdict(data)
    v["regulator"] = v["regulator"].strip()
    return v


@strawberry.type
class ComplianceSummary:
    obligations_due_30_days: int
    obligations_overdue: int
    policies_due_for_review: int
    pending_attestations: int
    open_conflicts: int
    my_training_hours_this_year: Decimal


# ---------------------------------------------------------------- inputs ---
@strawberry.input
class ObligationInput:
    entity_id: strawberry.ID
    regulator: str
    title: str
    due_date: date
    frequency: str = "QUARTERLY"
    legal_reference: str = ""
    owner_id: strawberry.ID | None = None
    oversight_board_id: strawberry.ID | None = None
    penalty_note: str = ""


@strawberry.input
class ConflictInput:
    description: str
    nature: str = "OTHER"
    kind: str = "AD_HOC"
    counterparty: str = ""
    board_id: strawberry.ID | None = None
    agenda_item_id: strawberry.ID | None = None


@strawberry.input
class GiftInput:
    counterparty: str
    description: str
    value: Decimal
    date: date
    direction: str = "RECEIVED"
    currency: str = "KES"


@strawberry.input
class TrainingInput:
    title: str
    hours: Decimal
    completed_on: date
    provider: str = ""
    topic: str = ""


def _is_compliance_admin(user) -> bool:
    return services.sees_every_register(user)


def _visible_conflicts(user, mine_only: bool):
    qs = ConflictDeclaration.objects.select_related("user", "reviewed_by", "agenda_item__meeting")
    if mine_only:
        return qs.filter(user=user)
    if _is_compliance_admin(user):
        return qs
    return qs.filter(Q(user=user) | services.decidable_conflicts_q(user)).distinct()


# ---------------------------------------------------------------- schema ---
@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def regulatory_obligations(self, info: Info, entity_id: strawberry.ID | None = None,
                               status: str | None = None) -> list[RegulatoryObligationType]:
        user = get_user(info)
        qs = services.visible_obligations(user).select_related(
            "entity", "owner", "oversight_board", "submitted_by", "evidence_confirmed_by")
        if entity_id:
            qs = qs.filter(entity_id=entity_id)
        if status:
            qs = qs.filter(status=status)
        return list(qs[:500])

    @strawberry.field(permission_classes=[IsAuthenticated])
    def policies(self, info: Info, entity_id: strawberry.ID | None = None) -> list[PolicyType]:
        user = get_user(info)
        qs = services.visible_policies(user).select_related(
            "entity", "owner", "approving_resolution", "approval_proposed_by", "board_approved_by", "approval_rejected_by")
        if entity_id:
            qs = qs.filter(entity_id=entity_id)
        return list(qs)

    @strawberry.field(permission_classes=[IsAuthenticated])
    def conflict_declarations(self, info: Info, mine_only: bool = True) -> list[ConflictDeclarationType]:
        user = get_user(info)
        return list(_visible_conflicts(user, mine_only)[:500])

    @strawberry.field(permission_classes=[IsAuthenticated])
    def gift_register(self, info: Info, mine_only: bool = True) -> list[GiftRegisterEntryType]:
        user = get_user(info)
        qs = GiftRegisterEntry.objects.select_related("user", "approved_by")
        if mine_only or not _is_compliance_admin(user):
            qs = qs.filter(user=user)
        return list(qs)

    @strawberry.field(permission_classes=[IsAuthenticated])
    def training_records(self, info: Info, user_id: strawberry.ID | None = None) -> list[TrainingRecordType]:
        user = get_user(info)
        target = user_id if (user_id and _is_compliance_admin(user)) else user.id
        return list(TrainingRecord.objects.filter(user_id=target).select_related("user", "verified_by", "rejected_by")
                    .order_by("-completed_on"))

    @strawberry.field(permission_classes=[IsAuthenticated])
    def training_to_verify(self, info: Info) -> list[TrainingRecordType]:
        """MC12: records awaiting verification that this user may verify (never their own)."""
        user = get_user(info)
        qs = (TrainingRecord.objects.filter(verified=False, rejected_at__isnull=True).exclude(user=user)
              .select_related("user").order_by("submitted_at"))
        return [t for t in qs if services.is_training_checker(user, t)]

    @strawberry.field(permission_classes=[IsAuthenticated])
    def gifts_to_decide(self, info: Info) -> list[GiftRegisterEntryType]:
        """MC11: entries awaiting a decision that this user may take (never their own)."""
        user = get_user(info)
        qs = (GiftRegisterEntry.objects.filter(accepted__isnull=True).exclude(user=user)
              .select_related("user", "approved_by").order_by("created_at"))
        return [g for g in qs if services.can_decide_gift(user, g)]

    @strawberry.field(permission_classes=[IsAuthenticated])
    def filings_to_confirm(self, info: Info) -> list[RegulatoryObligationType]:
        """MC10: submitted filings whose evidence this user may confirm (never their own)."""
        user = get_user(info)
        qs = (RegulatoryObligation.objects.filter(status=RegulatoryObligation.Status.SUBMITTED,
                                                  evidence_confirmed_at__isnull=True)
              .exclude(submitted_by=user).exclude(owner=user)
              .select_related("entity", "owner", "oversight_board", "submitted_by", "evidence_confirmed_by")
              .order_by("submitted_at"))
        return [ob for ob in qs if services.is_filing_checker(user, ob)]

    @strawberry.field(permission_classes=[IsAuthenticated])
    def fit_and_proper(self, info: Info) -> list[FitAndProperType]:
        user = get_user(info)
        qs = FitAndProperAssessment.objects.select_related("user", "entity")
        if not _is_compliance_admin(user):
            qs = qs.filter(user=user)
        return list(qs)

    @strawberry.field(permission_classes=[IsAuthenticated])
    def compliance_summary(self, info: Info) -> ComplianceSummary:
        user = get_user(info)
        today = timezone.localdate()
        ob = services.visible_obligations(user).exclude(status__in=RegulatoryObligation.CLOSED_STATUSES)
        attest_needed = Policy.objects.filter(status=Policy.Status.APPROVED, requires_attestation=True)
        pending = attest_needed.exclude(Exists(PolicyAttestation.objects.filter(
            policy=OuterRef("pk"), user=user, policy_version=OuterRef("version")))).count()
        hours = TrainingRecord.objects.filter(user=user, completed_on__year=today.year).aggregate(h=Sum("hours"))["h"]
        return ComplianceSummary(
            obligations_due_30_days=ob.filter(due_date__range=(today, today + timedelta(days=30))).count(),
            obligations_overdue=ob.filter(due_date__lt=today).count(),
            policies_due_for_review=services.visible_policies(user).filter(next_review_on__lte=today).count(),
            pending_attestations=pending,
            open_conflicts=_visible_conflicts(user, mine_only=False).filter(status="DECLARED").count(),
            my_training_hours_this_year=hours or Decimal("0"),
        )


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAdmin], description="Record a director's or key person's fit-and-proper status (M08)")
    def record_fit_and_proper(self, info: Info, data: FitAndProperInput) -> FitAndProperType:
        user = get_user(info)
        v = _fit_and_proper_values(data)
        fp = FitAndProperAssessment.objects.create(user_id=v.pop("user_id"), entity_id=v.pop("entity_id"), created_by=user, **v)
        log_event("FIT_AND_PROPER_RECORDED", actor=user, obj=fp, metadata={"status": fp.status, "subject": str(fp.user_id)})
        return fp

    @strawberry.mutation(permission_classes=[IsAdmin])
    def update_fit_and_proper(self, info: Info, id: strawberry.ID, data: FitAndProperInput) -> FitAndProperType:
        user = get_user(info)
        fp = FitAndProperAssessment.objects.get(pk=id)
        v = _fit_and_proper_values(data)
        before = fp.status
        fp.user_id, fp.entity_id = v.pop("user_id"), v.pop("entity_id")
        for k, val in v.items():
            setattr(fp, k, val)
        fp.save()
        log_event("FIT_AND_PROPER_UPDATED", actor=user, obj=fp, metadata={"from": before, "to": fp.status, "subject": str(fp.user_id)})
        return fp

    @strawberry.mutation(permission_classes=[IsAdmin])
    def create_obligation(self, info: Info, data: ObligationInput) -> RegulatoryObligationType:
        user = get_user(info)
        check_choice(data.frequency, RegulatoryObligation.Frequency, "frequency")
        from apps.accounts.models import User
        from apps.entities.models import Entity

        if not Entity.objects.filter(pk=data.entity_id, is_active=True).exists():
            raise ValidationFailed("Choose an active entity.")
        if data.owner_id and not User.objects.filter(pk=data.owner_id, is_active=True).exists():
            raise ValidationFailed("The owner must be an active user.")
        if not data.title.strip() or not data.regulator.strip():
            raise ValidationFailed("Give the filing a title and a regulator.")
        v = strawberry.asdict(data)
        if data.oversight_board_id:
            from apps.entities.models import Board

            if not Board.objects.filter(pk=data.oversight_board_id).exists():
                raise ValidationFailed("Unknown oversight board.")
        ob = RegulatoryObligation.objects.create(
            entity_id=v.pop("entity_id"), owner_id=v.pop("owner_id"), oversight_board_id=v.pop("oversight_board_id"),
            created_by=user, **v)
        log_event("OBLIGATION_CREATED", actor=user, obj=ob)
        return ob

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def mark_obligation_submitted(self, info: Info, id: strawberry.ID, submitted_on: date | None = None,
                                  evidence_document_id: strawberry.ID | None = None,
                                  evidence_note: str = "") -> RegulatoryObligationType:
        """M08-R2 / W7 step 4: the owner (or company secretary) marks it submitted with evidence."""
        user = get_user(info)
        ob = RegulatoryObligation.objects.get(pk=id)
        if ob.owner_id != user.id and user.role not in Role.ADMINS:
            raise PermissionDenied("Only the obligation owner or the company secretary can mark this filing submitted.")
        if ob.status == RegulatoryObligation.Status.WAIVED:
            raise ValidationFailed("This filing has been waived.")
        if ob.evidence_confirmed_at:
            raise ValidationFailed("The evidence for this filing has already been confirmed.")
        evidence_note = evidence_note.strip()
        if not evidence_document_id and not evidence_note:
            raise ValidationFailed("Attach the evidence of submission (a document or a reference note).")
        if evidence_document_id:
            from apps.documents.access import get_document_for

            get_document_for(user, evidence_document_id)
        submitted_on = submitted_on or timezone.localdate()
        if submitted_on > timezone.localdate():
            raise ValidationFailed("The submission date cannot be in the future.")
        ob.status = RegulatoryObligation.Status.SUBMITTED
        ob.submitted_on = submitted_on
        ob.submitted_by = user
        ob.submitted_at = timezone.now()  # a corrected submission restarts the MC10 check (MC-R5)
        ob.evidence_id = evidence_document_id
        ob.evidence_note = evidence_note
        ob.save()
        nxt = services.create_next_occurrence(ob, actor=user)
        log_event("OBLIGATION_SUBMITTED", actor=user, obj=ob, metadata={
            "evidence_document": str(evidence_document_id) if evidence_document_id else None,
            "evidence_note": evidence_note, "next_occurrence": str(nxt.id) if nxt else None})
        return ob

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def confirm_obligation_evidence(self, info: Info, id: strawberry.ID) -> RegulatoryObligationType:
        """MC10 / W7 step 5: a company secretary or the Head of Risk and Compliance confirms the evidence;
        never the submitter or the owner."""
        user = get_user(info)
        return services.confirm_evidence(RegulatoryObligation.objects.get(pk=id), user)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def attest_policy(self, info: Info, policy_id: strawberry.ID) -> PolicyType:
        user = get_user(info)
        p = services.visible_policies(user).filter(pk=policy_id, status=Policy.Status.APPROVED).first()
        if p is None:
            raise ValidationFailed("Only approved policies can be attested.")
        PolicyAttestation.objects.get_or_create(policy=p, user=user, policy_version=p.version)
        log_event("POLICY_ATTESTED", actor=user, obj=p, metadata={"version": p.version})
        return p

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def declare_conflict(self, info: Info, data: ConflictInput) -> ConflictDeclarationType:
        user = get_user(info)
        check_choice(data.nature, ConflictDeclaration.Nature, "nature")
        check_choice(data.kind, ConflictDeclaration.Kind, "kind")
        v = strawberry.asdict(data)
        c = ConflictDeclaration.objects.create(
            user=user, board_id=v.pop("board_id"), agenda_item_id=v.pop("agenda_item_id"),
            period_year=timezone.localdate().year, created_by=user, **v,
        )
        log_event("CONFLICT_DECLARED", actor=user, obj=c)
        return c

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def review_conflict(self, info: Info, id: strawberry.ID, status: str) -> ConflictDeclarationType:
        """MC4: the chair or secretary decides (vice chair or Group Company Secretary when the chair declares):
        NOTED (participate), RECUSED (papers hidden, no vote) or CLEARED."""
        user = get_user(info)
        check_choice(status, ConflictDeclaration.Status, "status")
        if status == ConflictDeclaration.Status.DECLARED:
            raise ValidationFailed("Choose noted, recused or cleared.")
        c = ConflictDeclaration.objects.select_related("agenda_item__meeting").get(pk=id)
        return services.decide_conflict(c, user, status)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def record_gift(self, info: Info, data: GiftInput) -> GiftRegisterEntryType:
        user = get_user(info)
        check_choice(data.direction, GiftRegisterEntry.Direction, "direction")
        if len(data.currency) != 3 or not data.currency.isalpha():
            raise ValidationFailed("Currency must be an ISO 4217 code.")
        v = strawberry.asdict(data)
        v["currency"] = v["currency"].upper()
        g = GiftRegisterEntry.objects.create(user=user, created_by=user, **v)  # accepted stays undecided (MC11)
        log_event("GIFT_RECORDED", actor=user, obj=g)
        return g

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def decide_gift(self, info: Info, id: strawberry.ID, accepted: bool) -> GiftRegisterEntryType:
        """MC11: the company secretary accepts or declines a gift entry; never the recipient."""
        return services.decide_gift(GiftRegisterEntry.objects.get(pk=id), get_user(info), accepted)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def record_training(self, info: Info, data: TrainingInput) -> TrainingRecordType:
        """MC12 maker step: the director records their own training; it stays unverified until checked."""
        user = get_user(info)
        if data.hours <= 0:
            raise ValidationFailed("Hours must be more than zero.")
        t = TrainingRecord.objects.create(user=user, created_by=user, **strawberry.asdict(data))
        log_event("TRAINING_RECORDED", actor=user, obj=t)
        return t

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def update_training(self, info: Info, id: strawberry.ID, data: TrainingInput) -> TrainingRecordType:
        """The director corrects their own record; verification starts again (MC-R5)."""
        user = get_user(info)
        t = TrainingRecord.objects.get(pk=id)
        if data.hours <= 0:
            raise ValidationFailed("Hours must be more than zero.")
        return services.update_training(t, user, strawberry.asdict(data))

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def verify_training(self, info: Info, id: strawberry.ID) -> TrainingRecordType:
        """MC12: the company secretary verifies; never the director whose record it is."""
        user = get_user(info)
        return services.verify_training(TrainingRecord.objects.get(pk=id), user)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def reject_training(self, info: Info, id: strawberry.ID, reason: str) -> TrainingRecordType:
        user = get_user(info)
        return services.reject_training(TrainingRecord.objects.get(pk=id), user, reason)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def propose_policy_approval(self, info: Info, id: strawberry.ID, resolution_reference: str) -> PolicyType:
        """MC14 maker step: the owner links the passed resolution; the company secretary then sets APPROVED."""
        user = get_user(info)
        p = services.visible_policies(user).filter(pk=id).first()
        if p is None:
            raise PermissionDenied()
        if not services.can_propose_policy_approval(user, p):
            raise PermissionDenied("Only the policy owner can propose board approval of a draft or under-review policy.")
        return propose_board_approval(p, user, resolution_by_reference(resolution_reference), entity_id=p.entity_id,
                                      board_id=p.approving_board_id, event="POLICY_APPROVAL_PROPOSED")

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def approve_policy(self, info: Info, id: strawberry.ID) -> PolicyType:
        """MC14 checker step: the company secretary marks the policy approved against the passed resolution."""
        user = get_user(info)
        p = Policy.objects.select_related("approving_resolution__board").get(pk=id)
        return set_board_approval(p, user, entity_id=p.entity_id, board_id=p.approving_board_id,
                                  event="POLICY_BOARD_APPROVED",
                                  apply={"status": Policy.Status.APPROVED, "approved_on": timezone.localdate()})

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def reject_policy_approval(self, info: Info, id: strawberry.ID, reason: str) -> PolicyType:
        user = get_user(info)
        p = Policy.objects.select_related("approving_resolution").get(pk=id)
        return reject_board_approval(p, user, reason, "POLICY_APPROVAL_REJECTED")
