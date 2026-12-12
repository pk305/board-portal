from datetime import date

import strawberry
import strawberry_django
from strawberry import auto

from apps.accounts.types import UserType
from apps.core.models import ListOption

from .models import Board, BoardMembership, Entity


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
