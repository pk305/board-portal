from datetime import date

import strawberry
import strawberry_django
from strawberry import auto

from apps.accounts.types import UserType
from apps.approvals.pending import PendingApproval, pending_approvals_for
from apps.core.models import ListOption

from .models import Board, BoardMembership, Entity


def _sees_seat_changes(info: strawberry.Info, board_id) -> bool:
    """Proposed seat changes are shown to the board's chair and secretary and to MC3 makers."""
    from .access import can_manage_board
    from .approval_actions import may_propose_member_changes

    user = info.context.request.user
    return can_manage_board(user, board_id) or may_propose_member_changes(user, board_id)


def _directory_ids(info: strawberry.Info):
    """Boards whose name, committees and members the viewer may list (S1, document 02 "User roles").

    Access follows seats; auditors see every board. Group Company Secretary designation
    holders also see every board because they propose seat changes on any of them (MC3).
    None means every board.
    """
    from apps.accounts.designations import Designation, has_designation

    from .access import visible_boards

    cache = info.context.__dict__.setdefault("_board_directory_ids", {})
    user = info.context.request.user
    if user.pk not in cache:
        if not getattr(user, "is_authenticated", False):
            cache[user.pk] = set()
        elif has_designation(user, Designation.GROUP_COMPANY_SECRETARY):
            cache[user.pk] = None
        else:
            cache[user.pk] = set(visible_boards(user).values_list("id", flat=True))
    return cache[user.pk]


def _in_directory(info: strawberry.Info, boards) -> list:
    ids = _directory_ids(info)
    return [b for b in boards if ids is None or b.pk in ids]


@strawberry_django.type(Entity)
class EntityType:
    id: auto
    name: auto
    short_name: auto
    entity_type: auto
    registration_number: auto
    country: auto
    reporting_currency: auto
    regulator: auto
    licence_number: auto
    licence_expiry: auto
    financial_year_end: auto
    ownership_percent: auto
    is_active: auto
    parent: "EntityType | None"

    @strawberry_django.field(description="Boards of this entity the viewer may see (seats; auditors and the Group Company Secretary see all)")
    def boards(self, root: Entity, info: strawberry.Info) -> list["BoardType"]:
        return _in_directory(info, root.boards.all())

    @strawberry_django.field(only=["entity_type"])
    def entity_type_label(self, root: Entity) -> str:
        return ListOption.label_for(ListOption.ListName.ENTITY_TYPE, root.entity_type)


@strawberry_django.type(BoardMembership)
class BoardMembershipType:
    id: auto
    user: UserType
    position: auto
    is_voting: auto
    start_date: auto
    end_date: auto
    appointment_reference: auto
    regulator_approved_on: auto

    @strawberry_django.field
    def is_current(self, root: BoardMembership) -> bool:
        return root.is_current

    @strawberry_django.field(only=["board_id"])
    def board_id(self, root: BoardMembership) -> strawberry.ID:
        return strawberry.ID(str(root.board_id))

    @strawberry_django.field(description="MC3 changes to this seat awaiting a checker (board secretariat only).")
    def pending_approvals(self, root: BoardMembership, info: strawberry.Info) -> list[PendingApproval]:
        if not _sees_seat_changes(info, root.board_id):
            return []
        return pending_approvals_for(root)


@strawberry_django.type(Board)
class BoardType:
    id: auto
    name: auto
    kind: auto
    mandate: auto
    quorum_percent: auto
    min_meetings_per_year: auto
    is_active: auto
    entity: EntityType
    parent_board: "BoardType | None"

    @strawberry_django.field(description="Committees of this board the viewer may see")
    def committees(self, root: Board, info: strawberry.Info) -> list["BoardType"]:
        return _in_directory(info, root.committees.all())

    @strawberry_django.field(only=["kind"])
    def kind_label(self, root: Board) -> str:
        return ListOption.label_for(ListOption.ListName.COMMITTEE_KIND, root.kind)

    @strawberry_django.field(description="Current seats; empty unless the viewer may see this board")
    def members(self, root: Board, info: strawberry.Info) -> list[BoardMembershipType]:
        if not _in_directory(info, [root]):
            return []
        prefetched = "memberships" in getattr(root, "_prefetched_objects_cache", {})
        seats = root.memberships.all() if prefetched else root.memberships.select_related("user")
        return [m for m in seats if m.is_current]

    @strawberry_django.field(description="Whether the viewer holds the chair or secretary seat (manages the board)")
    def can_manage(self, root: Board, info: strawberry.Info) -> bool:
        from .access import can_manage_board

        return can_manage_board(info.context.request.user, root.pk)

    @strawberry_django.field(description="Whether the viewer may propose appointments, seat changes and retirements (MC3)")
    def can_propose_member_changes(self, root: Board, info: strawberry.Info) -> bool:
        from .approval_actions import may_propose_member_changes

        return may_propose_member_changes(info.context.request.user, root.pk)

    @strawberry_django.field(description="Appointments to this board awaiting a checker (MC3; board secretariat only)")
    def pending_appointments(self, root: Board, info: strawberry.Info) -> list[PendingApproval]:
        if not _sees_seat_changes(info, root.pk):
            return []
        return pending_approvals_for(root)


@strawberry.input
class EntityInput:
    name: str
    entity_type: str
    short_name: str = ""
    registration_number: str = ""
    country: str = "KE"
    reporting_currency: str = "KES"
    regulator: str = ""
    licence_number: str = ""
    licence_expiry: date | None = None
    parent_id: strawberry.ID | None = None


@strawberry.input
class BoardInput:
    entity_id: strawberry.ID
    name: str
    kind: str = "MAIN_BOARD"
    parent_board_id: strawberry.ID | None = None
    mandate: str = ""
    quorum_percent: int = 50


@strawberry.input
class MembershipInput:
    board_id: strawberry.ID
    user_id: strawberry.ID
    position: str = "MEMBER"
    is_voting: bool = True
    start_date: date | None = None
    appointment_reference: str = ""
