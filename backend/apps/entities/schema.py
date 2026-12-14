from datetime import date

import strawberry
from django.db.models import Prefetch
from strawberry.types import Info

from apps.approvals import services as approvals
from apps.approvals.types import ApprovalRequestType, to_type
from apps.audit.services import log_event
from apps.core.errors import ValidationFailed
from apps.core.permissions import IsAdmin, IsAuthenticated, get_user
from apps.core.models import ListOption
from apps.core.types import check_choice, check_list_option

from . import approval_actions
from .access import assert_board_access, visible_boards
from .models import Board, BoardMembership, Entity
from .types import BoardInput, BoardType, EntityInput, EntityType


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def entities(self, info: Info) -> list[EntityType]:
        get_user(info)
        # The board directory lists every entity's boards and seats: load them in four queries.
        return list(Entity.objects.filter(is_active=True).prefetch_related(
            Prefetch("boards", queryset=Board.objects.select_related("parent_board")),
            Prefetch("boards__memberships", queryset=BoardMembership.objects.select_related("user")),
        ))

    @strawberry.field(permission_classes=[IsAuthenticated])
    def my_boards(self, info: Info) -> list[BoardType]:
        return list(visible_boards(get_user(info)).filter(is_active=True).select_related("entity"))

    @strawberry.field(permission_classes=[IsAuthenticated])
    def board(self, info: Info, id: strawberry.ID) -> BoardType:
        user = get_user(info)
        assert_board_access(user, id)
        return Board.objects.select_related("entity").get(pk=id)


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAdmin])
    def create_entity(self, info: Info, data: EntityInput) -> EntityType:
        actor = get_user(info)
        check_list_option(data.entity_type, ListOption.ListName.ENTITY_TYPE, "entity_type")
        values = strawberry.asdict(data)
        parent_id = values.pop("parent_id")
        entity = Entity.objects.create(parent_id=parent_id, created_by=actor, **values)
        log_event("ENTITY_CREATED", actor=actor, obj=entity)
        return entity

    @strawberry.mutation(permission_classes=[IsAdmin])
    def create_board(self, info: Info, data: BoardInput) -> BoardType:
        actor = get_user(info)
        check_list_option(data.kind, ListOption.ListName.COMMITTEE_KIND, "kind")
        values = strawberry.asdict(data)
        board = Board.objects.create(
            entity_id=values.pop("entity_id"), parent_board_id=values.pop("parent_board_id"), created_by=actor, **values
        )
        log_event("BOARD_CREATED", actor=actor, obj=board)
        return board

    # ---- Seats: maker-checker MC3 (M02-R6). Each mutation submits a request and returns it;
    # the seat changes only when a chair of the board or the Group Company Secretary approves.
    @strawberry.mutation(permission_classes=[IsAuthenticated],
                         description="Submit an appointment for approval (MC3). Returns the pending request.")
    def appoint_member(
        self,
        info: Info,
        board_id: strawberry.ID,
        user_id: strawberry.ID,
        reason: str,
        position: str = "MEMBER",
        is_voting: bool = True,
        start_date: date | None = None,
        end_date: date | None = None,
        appointment_reference: str = "",
    ) -> ApprovalRequestType:
        actor = get_user(info)
        check_choice(position, BoardMembership.Position, "position")
        board = Board.objects.filter(pk=board_id).first()
        if board is None:
            raise ValidationFailed("Board not found.")
        req = approvals.submit(actor, approval_actions.APPOINT, board, {
            "user_id": str(user_id), "position": position, "is_voting": is_voting,
            "start_date": start_date, "end_date": end_date, "appointment_reference": appointment_reference,
        }, reason)
        return to_type(req)

    @strawberry.mutation(permission_classes=[IsAuthenticated],
                         description="Submit a change of position or voting right for approval (MC3).")
    def change_membership(
        self,
        info: Info,
        membership_id: strawberry.ID,
        reason: str,
        position: str | None = None,
        is_voting: bool | None = None,
        effective_date: date | None = None,
    ) -> ApprovalRequestType:
        actor = get_user(info)
        if position is not None:
            check_choice(position, BoardMembership.Position, "position")
        m = _membership(membership_id)
        req = approvals.submit(actor, approval_actions.CHANGE, m, {
            "position": position, "is_voting": is_voting, "effective_date": effective_date}, reason)
        return to_type(req)

    @strawberry.mutation(permission_classes=[IsAuthenticated],
                         description="Submit a retirement (end of term) for approval (MC3).")
    def end_membership(self, info: Info, membership_id: strawberry.ID, reason: str,
                       end_date: date | None = None) -> ApprovalRequestType:
        actor = get_user(info)
        m = _membership(membership_id)
        req = approvals.submit(actor, approval_actions.RETIRE, m, {"end_date": end_date}, reason)
        return to_type(req)


def _membership(membership_id) -> BoardMembership:
    m = BoardMembership.objects.select_related("board", "user").filter(pk=membership_id).first()
    if m is None:
        raise ValidationFailed("Seat not found.")
    return m
