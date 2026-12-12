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
    boards: list["BoardType"]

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
    committees: list["BoardType"]

    @strawberry_django.field(only=["kind"])
    def kind_label(self, root: Board) -> str:
        return ListOption.label_for(ListOption.ListName.COMMITTEE_KIND, root.kind)

    @strawberry_django.field
    def members(self, root: Board) -> list[BoardMembershipType]:
        return [m for m in root.memberships.select_related("user") if m.is_current]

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
