"""Maker-checker for risk figures and reinsurance approval (document 02 MC13, MC14, M07-R6; document 03 W8).

MC13 - capital positions and KRI readings are recorded as drafts by a Finance or Risk
executive and confirmed by a *second* executive holding the CFO or CRO designation.
The Head of Risk and Compliance is not a checker here: MC13 names only "CFO or Chief
Risk Officer" (MC10 is where Head of Risk and Compliance appears).

MC14 - a placement is marked board-approved only against a PASSED resolution, by the
company secretary, and never by the person who owns or proposed it.

MC-R7 - there is no self-approval fallback. When no eligible checker other than the
maker exists, the Group Company Secretary checks; when they are the maker, the Group CEO.
"""
from django.db.models import Q
from django.utils import timezone

from apps.accounts.designations import Designation, has_designation, users_with_designation
from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.permissions import Role
from apps.entities.access import can_manage_board

from .models import CapitalPosition, KriReading, ReinsurancePlacement

FIGURE_CHECKERS = (Designation.CFO, Designation.CRO)
# Roles that can never act as a checker on board figures.
NON_CHECKER_ROLES = {Role.OBSERVER}


# ----------------------------------------------------------- MC-R7 helper --
def _holder_ids(*codes) -> set:
    """Ids of active users holding any of `codes`; memoised per GraphQL query (one query per list screen)."""
    from apps.core.request_cache import memo

    return memo(("designation_holders", tuple(sorted(str(c) for c in codes))),
                lambda: set(users_with_designation(*codes).values_list("id", flat=True)))


def fallback_checker(user, maker_ids, primary_exists: bool) -> bool:
    """MC-R7: if no primary checker other than the maker exists, the Group Company Secretary
    checks; when every Group Company Secretary is a maker, the Group CEO."""
    if primary_exists or user.id in maker_ids:
        return False
    if _holder_ids(Designation.GROUP_COMPANY_SECRETARY) - set(maker_ids):
        return has_designation(user, Designation.GROUP_COMPANY_SECRETARY)
    return has_designation(user, Designation.GROUP_CEO)


# ------------------------------------------------------------------- MC13 --
def _makers(fig) -> set:
    return {fig.recorded_by_id} if fig.recorded_by_id else set()


def is_figure_checker(user, fig) -> bool:
    """MC13 + MC-R1: a CFO or CRO who did not record the figure (MC-R7 fallback otherwise)."""
    if not getattr(user, "is_authenticated", False) or user.role in NON_CHECKER_ROLES:
        return False
    makers = _makers(fig)
    if user.id in makers:
        return False
    if has_designation(user, *FIGURE_CHECKERS):
        return True
    primary = bool(_holder_ids(*FIGURE_CHECKERS) - makers)
    return fallback_checker(user, makers, primary)


def can_check_figure(user, fig) -> bool:
    return fig.confirmed_at is None and fig.rejected_at is None and is_figure_checker(user, fig)


def _figure_meta(fig) -> dict:
    return {"recorded_by": str(fig.recorded_by_id) if fig.recorded_by_id else None,
            "recorded_at": fig.recorded_at.isoformat() if fig.recorded_at else None}


def record_figure(fig, user, values: dict, event: str) -> bool:
    """Apply new values. Any change restarts the check (MC-R5). Returns True if it changed."""
    # A returned figure may be resubmitted unchanged (e.g. after the checker's query was answered).
    changed = fig._state.adding or fig.rejected_at is not None or any(getattr(fig, k) != v for k, v in values.items())
    if not changed:
        return False
    previous = None if fig._state.adding else {k: str(getattr(fig, k)) for k in values}
    was_confirmed = fig.confirmed_at is not None
    for k, v in values.items():
        setattr(fig, k, v)
    fig.restart_check(user)
    fig.save()
    log_event(event, actor=user, obj=fig, metadata={
        **_figure_meta(fig), "status": "DRAFT", "previous": previous,
        "new": {k: str(v) for k, v in values.items()}, "confirmation_reset": was_confirmed})
    return True


def confirm_figure(fig, user, event: str):
    if user.id in _makers(fig):
        raise PermissionDenied("A figure must be confirmed by someone other than the person who recorded it.")
    if fig.confirmed_at:
        raise ValidationFailed("This figure has already been confirmed.")
    if fig.rejected_at:
        raise ValidationFailed("This figure was returned to the person who recorded it; it can be confirmed once they record it again.")
    if not is_figure_checker(user, fig):
        raise PermissionDenied("Only a second executive holding the CFO or Chief Risk Officer designation can confirm this figure.")
    fig.confirmed_by, fig.confirmed_at = user, timezone.now()
    fig.save(update_fields=["confirmed_by", "confirmed_at"])
    log_event(event, actor=user, obj=fig, metadata={
        **_figure_meta(fig), "decision": "CONFIRMED", "checked_by": str(user.id),
        "checked_at": fig.confirmed_at.isoformat()})
    return fig


def reject_figure(fig, user, reason: str, event: str):
    reason = (reason or "").strip()
    if not reason:
        raise ValidationFailed("Give a reason for returning this figure.")
    if user.id in _makers(fig):
        raise PermissionDenied("A figure must be checked by someone other than the person who recorded it.")
    if fig.confirmed_at:
        raise ValidationFailed("This figure has already been confirmed.")
    if fig.rejected_at:
        raise ValidationFailed("This figure has already been returned.")
    if not is_figure_checker(user, fig):
        raise PermissionDenied("Only a second executive holding the CFO or Chief Risk Officer designation can check this figure.")
    fig.rejected_by, fig.rejected_at, fig.rejection_reason = user, timezone.now(), reason[:500]
    fig.save(update_fields=["rejected_by", "rejected_at", "rejection_reason"])
    log_event(event, actor=user, obj=fig, metadata={
        **_figure_meta(fig), "decision": "REJECTED", "reason": fig.rejection_reason,
        "checked_by": str(user.id), "checked_at": fig.rejected_at.isoformat()})
    return fig


# ------------------------------------------------------------------- MC14 --
def check_approving_resolution(resolution, entity_id, board_id=None) -> None:
    """MC14: the resolution must be PASSED and belong to the record's board (if it names one),
    or to a board of the record's entity or of its parent (a group board approving for a subsidiary)."""
    from apps.entities.models import Entity
    from apps.resolutions.models import Resolution

    if resolution is None:
        raise ValidationFailed("Link the passed resolution (M06) that approved this.")
    if resolution.status != Resolution.Status.PASSED:
        raise ValidationFailed(f"Resolution {resolution.reference} has not passed.")
    if board_id:
        if resolution.board_id != board_id:
            raise ValidationFailed(f"Resolution {resolution.reference} was not passed by the approving board.")
        return
    parent_id = Entity.objects.filter(pk=entity_id).values_list("parent_id", flat=True).first()
    if resolution.board.entity_id not in {entity_id, parent_id}:
        raise ValidationFailed(f"Resolution {resolution.reference} belongs to another company's board.")


def approval_makers(obj) -> set:
    owner_id = getattr(obj, "owner_id", None) or obj.created_by_id
    return {i for i in (owner_id, obj.approval_proposed_by_id) if i}


def is_approval_checker(user, obj) -> bool:
    """MC14 checker: the company secretary - a COMPANY_SECRETARY who holds the secretary/chair seat
    on the resolution's board, or the Group Company Secretary - never the owner or proposer."""
    if not getattr(user, "is_authenticated", False) or not obj.approving_resolution_id:
        return False
    makers = approval_makers(obj)
    if user.id in makers:
        return False
    board_id = obj.approving_resolution.board_id
    if has_designation(user, Designation.GROUP_COMPANY_SECRETARY):
        return True
    if user.role == Role.COMPANY_SECRETARY and can_manage_board(user, board_id):
        return True
    # MC-R7: no company secretary other than the maker - the Group CEO checks.
    others = bool(_holder_ids(Designation.GROUP_COMPANY_SECRETARY) - makers)
    return not others and has_designation(user, Designation.GROUP_CEO)


def can_set_board_approval(user, obj) -> bool:
    return obj.approval_pending and obj.approval_rejected_at is None and is_approval_checker(user, obj)


def propose_board_approval(obj, user, resolution, *, entity_id, board_id=None, event: str):
    if obj.board_approved_at:
        raise ValidationFailed("This is already recorded as board-approved.")
    check_approving_resolution(resolution, entity_id, board_id)
    obj.approving_resolution = resolution
    obj.approval_proposed_by, obj.approval_proposed_at = user, timezone.now()
    obj.approval_rejected_by = obj.approval_rejected_at = None
    obj.approval_rejection_reason = ""
    obj.save()
    log_event(event, actor=user, obj=obj, metadata={"resolution": resolution.reference, "status": "AWAITING_APPROVAL"})
    return obj


def set_board_approval(obj, user, *, entity_id, board_id=None, event: str, apply: dict | None = None):
    """The checker step. Re-validates the resolution at the moment it is applied."""
    if user.id in approval_makers(obj):
        raise PermissionDenied("Board approval must be set by someone other than the owner or the person who proposed it.")
    if not obj.approval_pending or obj.approval_rejected_at:
        raise ValidationFailed("Nothing is awaiting board approval here.")
    if not is_approval_checker(user, obj):
        raise PermissionDenied("Only the company secretary can record board approval.")
    check_approving_resolution(obj.approving_resolution, entity_id, board_id)
    obj.board_approved_by, obj.board_approved_at = user, timezone.now()
    for k, v in (apply or {}).items():
        setattr(obj, k, v)
    obj.save()
    log_event(event, actor=user, obj=obj, metadata={
        "resolution": obj.approving_resolution.reference, "decision": "APPROVED",
        "proposed_by": str(obj.approval_proposed_by_id), "proposed_at": obj.approval_proposed_at.isoformat(),
        "checked_by": str(user.id), "checked_at": obj.board_approved_at.isoformat()})
    return obj


def reject_board_approval(obj, user, reason: str, event: str):
    reason = (reason or "").strip()
    if not reason:
        raise ValidationFailed("Give a reason for returning this.")
    if user.id in approval_makers(obj):
        raise PermissionDenied("Board approval must be checked by someone other than the owner or the person who proposed it.")
    if not obj.approval_pending or obj.approval_rejected_at:
        raise ValidationFailed("Nothing is awaiting board approval here.")
    if not is_approval_checker(user, obj):
        raise PermissionDenied("Only the company secretary can check board approval.")
    obj.approval_rejected_by, obj.approval_rejected_at = user, timezone.now()
    obj.approval_rejection_reason = reason[:500]
    obj.save()
    log_event(event, actor=user, obj=obj, metadata={
        "resolution": obj.approving_resolution.reference if obj.approving_resolution_id else None,
        "decision": "REJECTED", "reason": obj.approval_rejection_reason,
        "proposed_by": str(obj.approval_proposed_by_id), "proposed_at": obj.approval_proposed_at.isoformat(),
        "checked_by": str(user.id), "checked_at": obj.approval_rejected_at.isoformat()})
    return obj


def clear_board_approval(obj, editor) -> bool:
    """MC-R5: changing the terms restarts the approval; the editor becomes the proposer, so they
    cannot set it themselves. Returns True if anything was reset."""
    if not (obj.board_approved_at or obj.approval_proposed_at):
        return False
    obj.board_approved_by = obj.board_approved_at = None
    obj.approval_proposed_by, obj.approval_proposed_at = editor, timezone.now()
    obj.approval_rejected_by = obj.approval_rejected_at = None
    obj.approval_rejection_reason = ""
    return True


# ---------------------------------------------------------------- MC-R8 ---
def pending_checks_for(user) -> list[dict]:
    """Items this user can check now: draft figures (CFO/CRO) and placements awaiting MC14
    (company secretary). Shape: {kind, title, link, waiting_since, board_id, entity_id}."""
    if not getattr(user, "is_authenticated", False):
        return []
    items: list[dict] = []
    pending = Q(confirmed_at__isnull=True, rejected_at__isnull=True)
    for cap in CapitalPosition.objects.filter(pending).exclude(recorded_by=user).select_related("entity"):
        if is_figure_checker(user, cap):
            items.append({"kind": "CAPITAL_POSITION", "title": f"Confirm capital position: {cap.entity.short_name or cap.entity.name}, "
                          f"{cap.period_end:%d %b %Y}", "link": "/risk#capital", "waiting_since": cap.recorded_at,
                          "board_id": None, "entity_id": cap.entity_id,
                          "id": cap.pk, "maker_id": cap.recorded_by_id})
    for r in KriReading.objects.filter(pending).exclude(recorded_by=user).select_related("kri__risk__entity"):
        if is_figure_checker(user, r):
            items.append({"kind": "KRI_READING", "title": f"Confirm KRI reading: {r.kri.name}, {r.period_end:%d %b %Y}",
                          "link": "/risk#register", "waiting_since": r.recorded_at, "board_id": None,
                          "entity_id": r.kri.risk.entity_id, "id": r.pk, "maker_id": r.recorded_by_id})
    placements = ReinsurancePlacement.objects.filter(
        approval_proposed_at__isnull=False, board_approved_at__isnull=True, approval_rejected_at__isnull=True,
    ).select_related("approving_resolution")
    for p in placements:
        if is_approval_checker(user, p):
            items.append({"kind": "PLACEMENT_BOARD_APPROVAL",
                          "title": f"Record board approval: {p.name} ({p.approving_resolution.reference})",
                          "link": "/risk#reinsurance", "waiting_since": p.approval_proposed_at,
                          "board_id": p.approving_resolution.board_id, "entity_id": p.entity_id,
                          "id": p.pk, "maker_id": p.approval_proposed_by_id})
    return items
