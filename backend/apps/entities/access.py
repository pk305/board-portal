"""Need-to-know access helpers (ISO/IEC 27001 A.5.15, A.8.3 information access restriction)."""
from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.core.errors import PermissionDenied
from apps.core.permissions import Role

from .models import Board, BoardMembership


# Document 02 "User roles": access follows the user's seats. Only auditors see
# every board (read-only). System administrators and company secretaries see and
# manage the boards where they hold a seat, never the others automatically.
MANAGING_SEATS = ("CHAIR", "SECRETARY")


def _sees_everything(user) -> bool:
    return user.role == Role.AUDITOR


def current_memberships(user) -> QuerySet:
    today = timezone.localdate()
    return BoardMembership.objects.filter(user=user, start_date__lte=today).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today)
    )


def visible_boards(user) -> QuerySet:
    if _sees_everything(user):
        return Board.objects.all()
    return Board.objects.filter(id__in=current_memberships(user).values("board_id"))


def visible_board_ids(user):
    return visible_boards(user).values("id")


def assert_board_access(user, board_id):
    if not visible_boards(user).filter(id=board_id).exists():
        raise PermissionDenied("You are not a member of this board or committee.")


def can_manage_board(user, board_id) -> bool:
    """Chair or secretary seat on the board (document 02: "Manage a board")."""
    from apps.core.request_cache import memo

    if board_id is None:
        return False
    managed = memo(("managed_boards", user.pk), lambda: {str(b) for b in managed_board_ids(user).values_list("board_id", flat=True)})
    return str(board_id) in managed


def assert_can_manage_board(user, board_id):
    if not can_manage_board(user, board_id):
        raise PermissionDenied("Only the chair or secretary of this board can do this.")


def voting_members(board):
    today = timezone.localdate()
    return BoardMembership.objects.filter(board=board, is_voting=True, start_date__lte=today).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today)
    ).exclude(position__in=[BoardMembership.Position.SECRETARY, BoardMembership.Position.INVITEE])


def managed_board_ids(user):
    """Boards where the user holds the chair or secretary seat."""
    return current_memberships(user).filter(position__in=MANAGING_SEATS).values("board_id")
