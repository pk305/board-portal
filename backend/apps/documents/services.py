"""Records controls (doc 02 M04-R7, M04-R9, M04-R11; ISO 15489, ISO/IEC 27001 A.5.33).

Disposal (MC6) and legal hold removal (MC7) are maker-checker actions; see
approval_actions.py. Placing a legal hold stays immediate because it protects records.
"""
from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.core.errors import ValidationFailed
from apps.core.permissions import Role
from apps.entities.access import can_manage_board, current_memberships


def can_manage_record(user, doc) -> bool:
    """Records controls (archive, legal hold): board chair/secretary, or administrators for group-wide records."""
    if not getattr(user, "is_authenticated", False) or not user.is_active:
        return False
    if doc.board_id:
        return can_manage_board(user, doc.board_id)
    return can_manage_group_library(user)


def can_manage_group_library(user) -> bool:
    """Group-wide library (no board): company secretaries and administrators."""
    return bool(getattr(user, "is_authenticated", False) and user.is_active and user.role in Role.ADMINS)


def can_upload(user, board_id, agenda_item=None) -> bool:
    """Board chair/secretary upload anywhere on their board; executives only to items they present (M04 roles)."""
    if not getattr(user, "is_authenticated", False) or not user.is_active:
        return False
    if board_id is None:
        return can_manage_group_library(user)
    if can_manage_board(user, board_id):
        return True
    return user.role == Role.EXECUTIVE and agenda_item is not None and agenda_item.presenter_id == user.id


def can_add_version(user, doc) -> bool:
    # Decision 14 Dec 2026: a record under legal hold is frozen; no new versions until Group Legal lifts it (MC7).
    if doc.legal_hold:
        return False
    # The agenda item is only needed for the presenter rule; don't load it per paper otherwise.
    if doc.board_id and doc.agenda_item_id and getattr(user, "role", None) == Role.EXECUTIVE:
        return can_upload(user, doc.board_id, doc.agenda_item)
    return can_upload(user, doc.board_id)


def can_view_read_receipts(user, doc) -> bool:
    """M04: read receipts and the access log go to the board's chair and secretary; auditors read them."""
    if not getattr(user, "is_authenticated", False) or not user.is_active or not doc.board_id:
        return False
    return user.role == Role.AUDITOR or can_manage_board(user, doc.board_id)


def can_archive(user, doc) -> bool:
    """M04-R7: archive, never delete; a record under legal hold cannot be archived."""
    return not doc.legal_hold and can_manage_record(user, doc)


def secretary_board_ids(user):
    return current_memberships(user).filter(position="SECRETARY").values("board_id")


def can_submit_disposal(user, doc) -> bool:
    """MC6 maker: the company secretary - the board's secretary for board records, a company
    secretary for group-wide records."""
    if not getattr(user, "is_authenticated", False) or not user.is_active:
        return False
    if doc.board_id:
        from apps.core.request_cache import memo

        seats = memo(("secretary_boards", user.pk),
                     lambda: {str(b) for b in secretary_board_ids(user).values_list("board_id", flat=True)})
        return str(doc.board_id) in seats
    return user.role == Role.COMPANY_SECRETARY


def disposal_scope_q(user) -> Q:
    """Records `user` may put forward for disposal (the M04-R9 list)."""
    q = Q(board_id__in=secretary_board_ids(user))
    if user.role == Role.COMPANY_SECRETARY:
        q |= Q(board__isnull=True)
    return q


def due_for_disposal(qs: QuerySet) -> QuerySet:
    """M04-R9: past retention, not on legal hold, disposal not yet approved."""
    return qs.filter(retention_until__lt=timezone.localdate(), legal_hold=False, disposal_approved_at__isnull=True)


def assert_disposable(doc) -> None:
    """Checked when the disposal is submitted and again when Group Legal approves it."""
    if doc.legal_hold:
        raise ValidationFailed("This record is under legal hold, so it cannot be disposed of.")
    if doc.disposal_approved_at:
        raise ValidationFailed("Disposal of this record has already been approved.")
    if doc.retention_until is None:
        raise ValidationFailed("This record is kept permanently.")
    if doc.retention_until >= timezone.localdate():
        raise ValidationFailed("This record has not passed its retention date.")


def assert_hold_removable(doc) -> None:
    if not doc.legal_hold:
        raise ValidationFailed("This record is not under legal hold.")
