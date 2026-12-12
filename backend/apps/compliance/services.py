"""Compliance rules (document 02 M08, document 03 W4 and W7)."""
import calendar
from datetime import date, timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.core.permissions import Role
from apps.entities.access import can_manage_board, current_memberships, visible_board_ids

from .models import ConflictDeclaration, Policy, RegulatoryObligation

# M08 "User roles": company secretary, system administrator, chair and auditor see every register.
REGISTER_READERS = Role.ADMINS | {Role.CHAIR, Role.AUDITOR}

FREQUENCY_MONTHS = {
    RegulatoryObligation.Frequency.MONTHLY: 1,
    RegulatoryObligation.Frequency.QUARTERLY: 3,
    RegulatoryObligation.Frequency.SEMI_ANNUAL: 6,
    RegulatoryObligation.Frequency.ANNUAL: 12,
}


def sees_every_register(user) -> bool:
    return user.role in REGISTER_READERS


# ------------------------------------------------------------ obligations --
def visible_obligations(user) -> QuerySet:
    """Every register for CS/SA/Chair/Auditor; otherwise the user's own filings, plus filings
    overseen by a board where they hold a current seat (the board's compliance summary).
    Observers see only filings they own."""
    qs = RegulatoryObligation.objects.all()
    if sees_every_register(user):
        return qs
    q = Q(owner=user)
    if user.role != Role.OBSERVER:
        q |= Q(oversight_board_id__in=visible_board_ids(user))
    return qs.filter(q)


def add_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def next_due_date(ob: RegulatoryObligation) -> date | None:
    months = FREQUENCY_MONTHS.get(ob.frequency)
    return add_months(ob.due_date, months) if months else None


def create_next_occurrence(ob: RegulatoryObligation, actor=None) -> RegulatoryObligation | None:
    """M08-R2: a submitted recurring filing creates the next one. Idempotent."""
    due = next_due_date(ob)
    if due is None:
        return None
    existing = RegulatoryObligation.objects.filter(previous=ob).first()
    if existing:
        return existing
    try:
        with transaction.atomic():
            return RegulatoryObligation.objects.create(
                previous=ob, entity_id=ob.entity_id, regulator=ob.regulator, title=ob.title,
                legal_reference=ob.legal_reference, frequency=ob.frequency, due_date=due, owner_id=ob.owner_id,
                oversight_board_id=ob.oversight_board_id, penalty_note=ob.penalty_note, created_by=actor,
            )
    except IntegrityError:  # concurrent submission created it first
        return RegulatoryObligation.objects.get(previous=ob)


def can_confirm_evidence(user, ob: RegulatoryObligation) -> bool:
    """MC10: the company secretary confirms the evidence; never the person who submitted it."""
    return (user.role == Role.COMPANY_SECRETARY and ob.status == RegulatoryObligation.Status.SUBMITTED
            and ob.evidence_confirmed_at is None and ob.submitted_by_id != user.id)


def flag_overdue_and_remind(today: date | None = None) -> int:
    """M08-R1 / W7: mark late filings overdue and tell the owner; remind owners 14, 7 and 1 days ahead.

    Intended to be called by the daily 07:00 scheduled check (apps.notifications.tasks.compliance_due_alerts).
    Owners are told once, when the filing becomes overdue.
    """
    from apps.notifications.services import notify

    today = today or timezone.localdate()
    open_qs = RegulatoryObligation.objects.exclude(status__in=RegulatoryObligation.CLOSED_STATUSES).select_related("owner")
    newly_overdue = list(open_qs.filter(due_date__lt=today).exclude(status=RegulatoryObligation.Status.OVERDUE))
    for ob in newly_overdue:
        ob.status = RegulatoryObligation.Status.OVERDUE
        ob.save(update_fields=["status", "updated_at"])
        if ob.owner and ob.owner.is_active:
            notify(ob.owner, "COMPLIANCE", f"Overdue filing: {ob.title}",
                   f"{ob.regulator} - was due {ob.due_date:%d %B %Y}.", "/compliance")
    for ob in open_qs.filter(due_date__in=[today + timedelta(days=d) for d in (14, 7, 1)]):
        if ob.owner and ob.owner.is_active:
            notify(ob.owner, "COMPLIANCE", f"Regulatory deadline: {ob.title}",
                   f"{ob.regulator} - due {ob.due_date:%d %B %Y}.", "/compliance")
    return len(newly_overdue)


# --------------------------------------------------------------- policies --
def visible_policies(user) -> QuerySet:
    """Draft policies are seen only by administrators and the policy owner."""
    qs = Policy.objects.exclude(status=Policy.Status.RETIRED)
    if user.role in Role.ADMINS:
        return qs
    return qs.filter(~Q(status=Policy.Status.DRAFT) | Q(owner=user))


# -------------------------------------------------------------- conflicts --
def conflict_board_id(c: ConflictDeclaration):
    if c.board_id:
        return c.board_id
    return c.agenda_item.meeting.board_id if c.agenda_item_id else None


def can_decide_conflict(user, c: ConflictDeclaration) -> bool:
    """MC4 / M08-R4 / W4: the chair or secretary of the board decides, never the declarer.
    If the declarer chairs the board, the vice chair or the board's secretary decides.
    Declarations not tied to a board go to the company secretary."""
    if c.user_id == user.id:
        return False
    board_id = conflict_board_id(c)
    if board_id is None:
        return user.role == Role.COMPANY_SECRETARY
    declarer_is_chair = current_memberships(c.user).filter(board_id=board_id, position="CHAIR").exists()
    if declarer_is_chair:
        return current_memberships(user).filter(board_id=board_id, position__in=("VICE_CHAIR", "SECRETARY")).exists()
    return can_manage_board(user, board_id)


def decidable_conflicts_q(user) -> Q:
    """Board-linked declarations the user may see because they manage (or vice-chair) that board."""
    boards = current_memberships(user).filter(position__in=("CHAIR", "SECRETARY", "VICE_CHAIR")).values("board_id")
    q = Q(board_id__in=boards) | Q(board__isnull=True, agenda_item__meeting__board_id__in=boards)
    if user.role == Role.COMPANY_SECRETARY:
        q |= Q(board__isnull=True, agenda_item__isnull=True)
    return q
