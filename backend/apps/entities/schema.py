from datetime import date

import strawberry
from django.utils import timezone
from strawberry.types import Info

from apps.audit.services import log_event
from apps.core.errors import ValidationFailed
from apps.core.permissions import IsAdmin, IsAuthenticated, get_user
from apps.core.models import ListOption
from apps.core.types import check_choice, check_list_option

from .access import assert_board_access, visible_boards
from .models import Board, BoardMembership, Entity
from .types import BoardInput, BoardMembershipType, BoardType, EntityInput, EntityType


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def entities(self, info: Info) -> list[EntityType]:
        get_user(info)
        return list(Entity.objects.filter(is_active=True))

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

    @strawberry.mutation(permission_classes=[IsAdmin])
    def appoint_member(
        self,
        info: Info,
        board_id: strawberry.ID,
        user_id: strawberry.ID,
        position: str = "MEMBER",
        is_voting: bool = True,
        start_date: date | None = None,
        appointment_reference: str = "",
    ) -> BoardMembershipType:
        actor = get_user(info)
        check_choice(position, BoardMembership.Position, "position")
        m = BoardMembership.objects.create(
            board_id=board_id, user_id=user_id, position=position, is_voting=is_voting,
            start_date=start_date or timezone.localdate(), appointment_reference=appointment_reference,
            created_by=actor,
        )
        log_event("MEMBER_APPOINTED", actor=actor, obj=m, metadata={"position": position})
        return m

    @strawberry.mutation(permission_classes=[IsAdmin])
    def end_membership(self, info: Info, membership_id: strawberry.ID, end_date: date | None = None) -> BoardMembershipType:
        actor = get_user(info)
        m = BoardMembership.objects.get(pk=membership_id)
        end = end_date or timezone.localdate()
        if end < m.start_date:
            raise ValidationFailed("End date cannot be before start date.")
        m.end_date = end
        m.save(update_fields=["end_date"])
        log_event("MEMBER_RETIRED", actor=actor, obj=m)
        return m
