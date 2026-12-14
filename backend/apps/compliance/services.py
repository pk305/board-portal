"""Compliance rules (document 02 M08, document 03 W4 and W7)."""
import calendar
from datetime import date, timedelta

from django.core.exceptions import EmptyResultSet
from django.db import IntegrityError, transaction
from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.permissions import Role
from apps.core.request_cache import memo
from apps.entities.access import current_memberships, visible_board_ids

from .models import ConflictDeclaration, GiftRegisterEntry, Policy, RegulatoryObligation, TrainingRecord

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


# ------------------------------------------------------ checker routing --
def _users():
    from apps.accounts.models import User

    return User.objects.filter(is_active=True)


def is_checker(user, excluded_ids, eligible: QuerySet) -> bool:
    """MC-R1 / MC-R7 for the native compliance checks: `user` checks if they are eligible and not
    excluded (the maker, the declarer, the recipient ...). When nobody eligible remains, the Group
    Company Secretary checks, or the Group CEO when the GCS is excluded. Never self-approval."""
    from apps.approvals.services import escalation_contacts

    if not getattr(user, "is_authenticated", False) or not user.is_active:
        return False
    excluded_ids = {i for i in excluded_ids if i}
    if user.id in excluded_ids:
        return False
    # Checker pools are small and the same for many rows of a register, so within one
    # GraphQL query each pool is read once (apps.core.request_cache), not once per row.
    active = eligible.filter(is_active=True)
    try:
        key = ("checker_pool", str(active.query))
    except EmptyResultSet:  # the pool is empty by construction
        key = None
    pool = (memo(key, lambda: set(active.values_list("pk", flat=True))) if key else set()) - excluded_ids
    if user.pk in pool:
        return True
    if pool:
        return False
    return user.pk in memo(("escalation", frozenset(excluded_ids)),
                           lambda: {u.pk for u in escalation_contacts(excluded_ids)})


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


def filing_makers(ob: RegulatoryObligation) -> set:
    """MC10: the submitter and the obligation owner never confirm the evidence for that filing."""
    return {i for i in (ob.submitted_by_id, ob.owner_id) if i}


def filing_checkers(ob: RegulatoryObligation) -> QuerySet:
    """MC10 / W7 step 5: a company secretary (role, or the Group Company Secretary) or the Head of
    Risk and Compliance confirms the evidence."""
    from apps.accounts.designations import Designation, users_with_designation

    return _users().filter(
        Q(role=Role.COMPANY_SECRETARY)
        | Q(pk__in=users_with_designation(Designation.GROUP_COMPANY_SECRETARY, Designation.HEAD_RISK_COMPLIANCE).values("pk")))


def awaiting_evidence_check(ob: RegulatoryObligation) -> bool:
    return ob.status == RegulatoryObligation.Status.SUBMITTED and ob.evidence_confirmed_at is None


def is_filing_checker(user, ob: RegulatoryObligation) -> bool:
    return is_checker(user, filing_makers(ob), filing_checkers(ob))


def can_confirm_evidence(user, ob: RegulatoryObligation) -> bool:
    """MC10: confirmable now by `user` - never the person who submitted it or the owner."""
    return awaiting_evidence_check(ob) and is_filing_checker(user, ob)


def confirm_evidence(ob: RegulatoryObligation, user) -> RegulatoryObligation:
    if user.id in filing_makers(ob):
        raise PermissionDenied("The evidence must be confirmed by someone other than the owner or the person who submitted it.")
    if not awaiting_evidence_check(ob):
        raise ValidationFailed("This filing is not awaiting confirmation.")
    if not is_filing_checker(user, ob):
        raise PermissionDenied("Only the company secretary or the Head of Risk and Compliance can confirm filing evidence.")
    ob.evidence_confirmed_by, ob.evidence_confirmed_at = user, timezone.now()
    ob.save(update_fields=["evidence_confirmed_by", "evidence_confirmed_at", "updated_at"])
    log_event("OBLIGATION_EVIDENCE_CONFIRMED", actor=user, obj=ob, metadata={
        "submitted_by": str(ob.submitted_by_id), "owner": str(ob.owner_id) if ob.owner_id else None,
        "submitted_at": ob.submitted_at.isoformat() if ob.submitted_at else None,
        "checked_by": str(user.id), "checked_at": ob.evidence_confirmed_at.isoformat()})
    return ob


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


def _board_seat_holders(board_id, positions) -> QuerySet:
    from apps.entities.models import BoardMembership

    today = timezone.localdate()
    return BoardMembership.objects.filter(board_id=board_id, position__in=positions, start_date__lte=today).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today)).values("user_id")


def declarer_chairs_board(c: ConflictDeclaration, board_id) -> bool:
    chairs = memo(("board_chairs", str(board_id)),
                  lambda: set(_board_seat_holders(board_id, ("CHAIR",)).values_list("user_id", flat=True)))
    return c.user_id in chairs


def conflict_checkers(c: ConflictDeclaration) -> QuerySet:
    """MC4 / M08-R4 / W4: the chair or secretary of the board decides. If the chair declares, the
    vice chair or the Group Company Secretary decides. Declarations not tied to a board go to the
    Group Company Secretary. (The declarer is excluded, with the MC-R7 fallback, by is_checker.)"""
    from apps.accounts.designations import Designation, users_with_designation

    gcs = users_with_designation(Designation.GROUP_COMPANY_SECRETARY).values("pk")
    board_id = conflict_board_id(c)
    if board_id is None:
        return _users().filter(pk__in=gcs)
    if declarer_chairs_board(c, board_id):
        return _users().filter(Q(pk__in=_board_seat_holders(board_id, ("VICE_CHAIR",))) | Q(pk__in=gcs))
    return _users().filter(pk__in=_board_seat_holders(board_id, ("CHAIR", "SECRETARY")))


def can_decide_conflict(user, c: ConflictDeclaration) -> bool:
    """No one decides their own declaration, whatever else they hold (M08-R7, MC-R1)."""
    return is_checker(user, {c.user_id}, conflict_checkers(c))


def decide_conflict(c: ConflictDeclaration, user, status: str) -> ConflictDeclaration:
    if c.user_id == user.id:
        raise PermissionDenied("No one may decide their own conflict declaration.")
    if not can_decide_conflict(user, c):
        raise PermissionDenied("Only the chair or secretary of the board can decide this declaration "
                               "(the vice chair or the Group Company Secretary when the chair declares).")
    previous = c.status
    c.status, c.reviewed_by, c.reviewed_at = status, user, timezone.now()
    c.save()
    if c.agenda_item:
        if status == ConflictDeclaration.Status.RECUSED:
            c.agenda_item.recused_users.add(c.user)
        else:
            c.agenda_item.recused_users.remove(c.user)
    log_event(f"CONFLICT_{status}", actor=user, obj=c, metadata={
        "declarer": str(c.user_id), "declared_at": c.created_at.isoformat(), "previous_status": previous,
        "decided_by": str(user.id), "decided_at": c.reviewed_at.isoformat()})
    return c


def decidable_conflicts_q(user) -> Q:
    """Declarations the user may see because they manage (or vice-chair) the board, plus any they
    may decide as the Group Company Secretary or the MC-R7 fallback."""
    from apps.accounts.designations import Designation, has_designation

    boards = current_memberships(user).filter(position__in=("CHAIR", "SECRETARY", "VICE_CHAIR")).values("board_id")
    q = Q(board_id__in=boards) | Q(board__isnull=True, agenda_item__meeting__board_id__in=boards)
    if has_designation(user, Designation.GROUP_COMPANY_SECRETARY, Designation.GROUP_CEO):
        candidates = (ConflictDeclaration.objects.exclude(user=user).exclude(status=ConflictDeclaration.Status.CLEARED)
                      .select_related("agenda_item__meeting"))
        q |= Q(pk__in=[c.pk for c in candidates if can_decide_conflict(user, c)])
    return q


# ------------------------------------------------------------------ gifts --
def gift_checkers(g: GiftRegisterEntry) -> QuerySet:
    """MC11: the company secretary (role, or the Group Company Secretary designation)."""
    from apps.accounts.designations import Designation, users_with_designation

    return _users().filter(Q(role=Role.COMPANY_SECRETARY)
                           | Q(pk__in=users_with_designation(Designation.GROUP_COMPANY_SECRETARY).values("pk")))


def can_decide_gift(user, g: GiftRegisterEntry) -> bool:
    """MC11: never the person who received or gave it (MC-R1); MC-R7 fallback to the GCS / Group CEO."""
    return g.accepted is None and is_checker(user, {g.user_id}, gift_checkers(g))


def decide_gift(g: GiftRegisterEntry, user, accepted: bool) -> GiftRegisterEntry:
    if g.user_id == user.id:
        raise PermissionDenied("You cannot decide your own gift entry.")
    if g.accepted is not None:
        raise ValidationFailed("This gift entry has already been decided.")
    if not can_decide_gift(user, g):
        raise PermissionDenied("Only the company secretary can decide gift entries.")
    g.accepted, g.approved_by, g.decided_at = accepted, user, timezone.now()
    g.save(update_fields=["accepted", "approved_by", "decided_at", "updated_at"])
    log_event("GIFT_ACCEPTED" if accepted else "GIFT_DECLINED", actor=user, obj=g, metadata={
        "recipient": str(g.user_id), "recorded_at": g.created_at.isoformat(),
        "decided_by": str(user.id), "decided_at": g.decided_at.isoformat()})
    return g


# --------------------------------------------------------------- training --
def is_training_checker(user, t: TrainingRecord) -> bool:
    """MC12 + MC-R1: the company secretary (role, or the Group Company Secretary designation)
    verifies; never the director whose record it is, whatever else they hold.
    MC-R7: with no other company secretary, the Group CEO checks."""
    from apps.accounts.designations import Designation, has_designation, users_with_designation
    from apps.accounts.models import User

    if not getattr(user, "is_authenticated", False) or user.id == t.user_id:
        return False
    if user.role == Role.COMPANY_SECRETARY or has_designation(user, Designation.GROUP_COMPANY_SECRETARY):
        return True
    secretaries = memo(("training_checkers",), lambda: set(
        User.objects.filter(is_active=True, role=Role.COMPANY_SECRETARY).values_list("pk", flat=True))
        | set(users_with_designation(Designation.GROUP_COMPANY_SECRETARY).values_list("pk", flat=True)))
    others = bool(secretaries - {t.user_id})
    return not others and has_designation(user, Designation.GROUP_CEO)


def can_check_training(user, t: TrainingRecord) -> bool:
    return not t.verified and t.rejected_at is None and is_training_checker(user, t)


def _training_meta(t: TrainingRecord) -> dict:
    return {"director": str(t.user_id), "submitted_at": t.submitted_at.isoformat(), "hours": str(t.hours)}


def verify_training(t: TrainingRecord, user) -> TrainingRecord:
    if t.user_id == user.id:
        raise PermissionDenied("No one may verify their own training record.")
    if t.verified:
        raise ValidationFailed("This training record is already verified.")
    if t.rejected_at:
        raise ValidationFailed("This record was returned to the director; it can be verified once they resubmit it.")
    if not is_training_checker(user, t):
        raise PermissionDenied("Only the company secretary can verify training records.")
    t.verified, t.verified_by, t.verified_at = True, user, timezone.now()
    t.save(update_fields=["verified", "verified_by", "verified_at", "updated_at"])
    log_event("TRAINING_VERIFIED", actor=user, obj=t, metadata={
        **_training_meta(t), "decision": "VERIFIED", "checked_by": str(user.id), "checked_at": t.verified_at.isoformat()})
    return t


def reject_training(t: TrainingRecord, user, reason: str) -> TrainingRecord:
    reason = (reason or "").strip()
    if not reason:
        raise ValidationFailed("Give a reason for returning this training record.")
    if t.user_id == user.id:
        raise PermissionDenied("No one may check their own training record.")
    if t.verified or t.rejected_at:
        raise ValidationFailed("This training record is not awaiting verification.")
    if not is_training_checker(user, t):
        raise PermissionDenied("Only the company secretary can check training records.")
    t.rejected_by, t.rejected_at, t.rejection_reason = user, timezone.now(), reason[:500]
    t.save(update_fields=["rejected_by", "rejected_at", "rejection_reason", "updated_at"])
    log_event("TRAINING_REJECTED", actor=user, obj=t, metadata={
        **_training_meta(t), "decision": "REJECTED", "reason": t.rejection_reason,
        "checked_by": str(user.id), "checked_at": t.rejected_at.isoformat()})
    return t


def update_training(t: TrainingRecord, user, values: dict) -> TrainingRecord:
    """Only the director edits their record; any change restarts verification (MC-R5)."""
    if t.user_id != user.id:
        raise PermissionDenied("Only the director who completed the training can change this record.")
    changed = [k for k, v in values.items() if getattr(t, k) != v]
    if not changed and not t.rejected_at:
        return t
    was = t.verification_status
    for k, v in values.items():
        setattr(t, k, v)
    t.restart_check()
    t.save()
    log_event("TRAINING_UPDATED", actor=user, obj=t, metadata={"changed": changed, "previous_status": was,
                                                                "status": "PENDING"})
    return t


# --------------------------------------------------- policy approval (MC14) --
def check_policy_resolution(p: Policy, resolution) -> None:
    from apps.risk.services import check_approving_resolution

    check_approving_resolution(resolution, p.entity_id, p.approving_board_id)


def can_propose_policy_approval(user, p: Policy) -> bool:
    """MC14 maker: the policy owner (or the company secretary / administrator maintaining the register)."""
    if p.status not in (Policy.Status.DRAFT, Policy.Status.UNDER_REVIEW):
        return False
    if p.approval_pending and p.approval_rejected_at is None:
        return False
    return p.owner_id == user.id or user.role in Role.ADMINS


# ---------------------------------------------------------------- MC-R8 ---
def pending_checks_for(user) -> list[dict]:
    """Items this user can check now (never their own): conflict declarations (MC4), filing evidence
    (MC10), gift entries (MC11), unverified training (MC12) and policies awaiting board approval (MC14).
    Shape: {kind, title, link, waiting_since, board_id, entity_id, id, maker_id}."""
    from apps.risk.services import is_approval_checker

    if not getattr(user, "is_authenticated", False):
        return []
    items: list[dict] = []
    conflicts = (ConflictDeclaration.objects.filter(status=ConflictDeclaration.Status.DECLARED).exclude(user=user)
                 .select_related("user", "board", "agenda_item__meeting__board"))
    for c in conflicts:
        if can_decide_conflict(user, c):
            board_id = conflict_board_id(c)
            board = c.board or (c.agenda_item.meeting.board if c.agenda_item_id else None)
            items.append({"kind": "CONFLICT_DECISION",
                          "title": f"Decide conflict declaration: {c.user.get_full_name()} - {c.get_nature_display()}",
                          "link": "/compliance#decisions", "waiting_since": c.created_at, "board_id": board_id,
                          "entity_id": board.entity_id if board else None, "id": c.pk, "maker_id": c.user_id})
    filings = (RegulatoryObligation.objects.filter(status=RegulatoryObligation.Status.SUBMITTED,
                                                   evidence_confirmed_at__isnull=True)
               .exclude(submitted_by=user).exclude(owner=user))
    for ob in filings:
        if is_filing_checker(user, ob):
            items.append({"kind": "FILING_EVIDENCE", "title": f"Confirm filing evidence: {ob.regulator} - {ob.title}",
                          "link": "/compliance#decisions", "waiting_since": ob.submitted_at or ob.updated_at,
                          "board_id": ob.oversight_board_id, "entity_id": ob.entity_id, "id": ob.pk,
                          "maker_id": ob.submitted_by_id or ob.owner_id})
    for g in GiftRegisterEntry.objects.filter(accepted__isnull=True).exclude(user=user).select_related("user"):
        if can_decide_gift(user, g):
            items.append({"kind": "GIFT_DECISION",
                          "title": f"Decide gift entry: {g.user.get_full_name()} - {g.counterparty}",
                          "link": "/compliance#decisions", "waiting_since": g.created_at, "board_id": None,
                          "entity_id": None, "id": g.pk, "maker_id": g.user_id})
    for t in TrainingRecord.objects.filter(verified=False, rejected_at__isnull=True).exclude(user=user).select_related("user"):
        if is_training_checker(user, t):
            items.append({"kind": "TRAINING_VERIFICATION", "title": f"Verify training: {t.user.get_full_name()} - {t.title}",
                          "link": "/compliance#training", "waiting_since": t.submitted_at, "board_id": None, "entity_id": None,
                          "id": t.pk, "maker_id": t.user_id})
    policies = Policy.objects.filter(approval_proposed_at__isnull=False, board_approved_at__isnull=True,
                                     approval_rejected_at__isnull=True).select_related("approving_resolution")
    for p in policies:
        if is_approval_checker(user, p):
            items.append({"kind": "POLICY_BOARD_APPROVAL",
                          "title": f"Record policy approval: {p.title} v{p.version} ({p.approving_resolution.reference})",
                          "link": "/compliance#policies", "waiting_since": p.approval_proposed_at,
                          "board_id": p.approving_resolution.board_id, "entity_id": p.entity_id,
                          "id": p.pk, "maker_id": p.approval_proposed_by_id})
    return items
