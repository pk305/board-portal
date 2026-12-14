from datetime import date, datetime
from typing import TYPE_CHECKING, Annotated

import strawberry
import strawberry_django
from strawberry import auto

from apps.accounts.types import UserType
from apps.approvals.pending import PendingApproval, pending_approval_for
from apps.entities.types import BoardType

from .models import (
    MEETING_STATUSES_SET_BY_WORKFLOW,
    MEETING_TRANSITIONS,
    ActionItem,
    AgendaItem,
    Attendance,
    Meeting,
    Minutes,
    MinutesVersion,
)

if TYPE_CHECKING:
    from apps.documents.types import DocumentType


def _request(info: strawberry.Info):
    return info.context.request


def _cache(info: strawberry.Info) -> dict:
    """Per-request memo for access checks repeated on every agenda item."""
    req = _request(info)
    if not hasattr(req, "_meetings_cache"):
        req._meetings_cache = {}
    return req._meetings_cache


def _can_manage(info: strawberry.Info, board_id) -> bool:
    from apps.entities.access import can_manage_board

    cache = _cache(info)
    key = ("manage", board_id)
    if key not in cache:
        cache[key] = can_manage_board(_request(info).user, board_id)
    return cache[key]


def _pack_approval(info: strawberry.Info, meeting: Meeting) -> PendingApproval | None:
    from .approval_actions import PUBLISH_PACK

    cache = _cache(info)
    key = ("pack_approval", meeting.pk)
    if key not in cache:
        cache[key] = pending_approval_for(meeting, PUBLISH_PACK)
    return cache[key]


@strawberry_django.type(Attendance)
class AttendanceType:
    id: auto
    user: UserType
    rsvp: auto
    mode: auto
    attended: auto
    apology_note: auto
    is_guest: auto


@strawberry_django.type(AgendaItem)
class AgendaItemType:
    id: auto
    order: auto
    number: auto
    title: auto
    description: auto
    item_type: auto
    duration_minutes: auto
    is_confidential: auto
    presenter: UserType | None

    @strawberry_django.field
    def children(self, root: AgendaItem, info: strawberry.Info) -> list["AgendaItemType"]:
        # One query per meeting, not per item: the visible agenda, grouped by parent.
        from .services import visible_agenda_items

        cache = _cache(info)
        key = ("children", root.meeting_id)
        if key not in cache:
            grouped: dict = {}
            items = visible_agenda_items(_request(info).user, root.meeting,
                                         AgendaItem.objects.filter(meeting_id=root.meeting_id), cache)
            for item in items.select_related("presenter").order_by("order"):
                grouped.setdefault(item.parent_id, []).append(item)
            cache[key] = grouped
        return cache[key].get(root.pk, [])

    @strawberry_django.field
    def documents(
        self, root: AgendaItem, info: strawberry.Info
    ) -> list[Annotated["DocumentType", strawberry.lazy("apps.documents.types")]]:
        # One query per meeting, not per item: the user's visible papers, grouped by item.
        from apps.documents.access import visible_documents

        cache = _cache(info)
        key = ("documents", root.meeting_id)
        if key not in cache:
            grouped: dict = {}
            docs = visible_documents(_request(info).user).filter(agenda_item__meeting_id=root.meeting_id)
            for doc in docs.select_related("current_version", "board"):
                grouped.setdefault(doc.agenda_item_id, []).append(doc)
            cache[key] = grouped
        return cache[key].get(root.pk, [])


@strawberry_django.type(MinutesVersion)
class MinutesVersionType:
    id: auto
    version: auto
    content: auto
    saved_by: UserType | None
    saved_at: auto


@strawberry_django.type(Minutes)
class MinutesType:
    id: auto
    content: auto
    status: auto
    version: auto
    approved_at: auto
    approved_by: UserType | None
    drafted_by: UserType | None
    content_sha256: auto
    updated_at: auto

    @strawberry_django.field
    def versions(self, root: Minutes, info: strawberry.Info) -> list[MinutesVersionType]:
        """Earlier drafts are working papers of the chair and secretary only."""
        if not _can_manage(info, root.meeting.board_id):
            return []
        return list(root.versions.select_related("saved_by"))

    @strawberry_django.field(description="Statuses the current user may move the minutes to (W6)")
    def next_statuses(self, root: Minutes, info: strawberry.Info) -> list[str]:
        from .services import minutes_next_statuses

        return minutes_next_statuses(_request(info).user, root)

    @strawberry_django.field(description="Whether the current user may edit the text (drafts only)")
    def can_edit(self, root: Minutes, info: strawberry.Info) -> bool:
        return root.status == Minutes.Status.DRAFT and _can_manage(info, root.meeting.board_id)

    @strawberry_django.field(description="MC5 approval routed to the Group Company Secretary, awaiting a checker")
    def pending_approval(self, root: Minutes, info: strawberry.Info) -> PendingApproval | None:
        if not _can_manage(info, root.meeting.board_id):
            return None
        from .approval_actions import APPROVE_MINUTES

        return pending_approval_for(root, APPROVE_MINUTES)

    @strawberry_django.field(description="MC-R7: no current chair may approve these circulated minutes (the chair "
                                         "wrote them, or there is no chair), so the approval must be routed")
    def needs_escalated_approval(self, root: Minutes, info: strawberry.Info) -> bool:
        from .services import minutes_need_escalated_approval

        return _can_manage(info, root.meeting.board_id) and minutes_need_escalated_approval(root)


@strawberry_django.type(ActionItem)
class ActionItemType:
    id: auto
    title: auto
    description: auto
    owner: UserType
    due_date: auto
    status: auto
    completed_at: auto
    update_note: auto

    @strawberry_django.field(only=["meeting_id"])
    def meeting_id(self, root: ActionItem) -> strawberry.ID:
        return strawberry.ID(str(root.meeting_id))


@strawberry_django.type(Meeting)
class MeetingType:
    id: auto
    reference: auto
    title: auto
    meeting_type: auto
    status: auto
    starts_at: auto
    ends_at: auto
    location: auto
    virtual_link: auto
    classification: auto
    pack_published_at: auto
    late_publication_reason: auto
    quorum_confirmed: auto
    board: BoardType
    attendance: list[AttendanceType]
    action_items: list[ActionItemType]

    @strawberry_django.field
    def agenda(self, root: Meeting, info: strawberry.Info) -> list[AgendaItemType]:
        from .services import visible_agenda_items

        qs = root.agenda_items.filter(parent__isnull=True).select_related("presenter")
        return list(visible_agenda_items(_request(info).user, root, qs, _cache(info)).order_by("order"))

    @strawberry_django.field
    def minutes(self, root: Meeting, info: strawberry.Info) -> MinutesType | None:
        """Draft and chair-review minutes are seen only by the chair and secretary (M05 user roles)."""
        minutes = getattr(root, "minutes", None)
        if minutes is None:
            return None
        if minutes.status in (Minutes.Status.DRAFT, Minutes.Status.CHAIR_REVIEW) and not _can_manage(info, root.board_id):
            return None
        return minutes

    @strawberry_django.field(description="Whether the current user holds the chair or secretary seat on this board")
    def can_manage(self, root: Meeting, info: strawberry.Info) -> bool:
        return _can_manage(info, root.board_id)

    @strawberry_django.field(description="Whether the viewer may add, edit, reorder or remove agenda items now (before publication, MC8)")
    def can_edit_agenda(self, root: Meeting, info: strawberry.Info) -> bool:
        from .services import agenda_editable

        return _can_manage(info, root.board_id) and agenda_editable(root)

    @strawberry_django.field(description="Whether the viewer may record attendance now (in progress or concluded, W2)")
    def can_record_attendance(self, root: Meeting, info: strawberry.Info) -> bool:
        from .services import attendance_recordable

        return _can_manage(info, root.board_id) and attendance_recordable(root)

    @strawberry_django.field(description="Statuses the current user may set with updateMeeting (W2)")
    def next_statuses(self, root: Meeting, info: strawberry.Info) -> list[str]:
        if not _can_manage(info, root.board_id):
            return []
        return [s for s in MEETING_TRANSITIONS.get(root.status, ()) if s not in MEETING_STATUSES_SET_BY_WORKFLOW]

    @strawberry_django.field(description="Whether the viewer may submit the pack for the chair's approval (MC8): "
                                         "the meeting is scheduled and no publication request is pending")
    def can_publish_pack(self, root: Meeting, info: strawberry.Info) -> bool:
        return (root.status == Meeting.Status.SCHEDULED and _can_manage(info, root.board_id)
                and _pack_approval(info, root) is None)

    @strawberry_django.field(description="The pack's publication request awaiting the chair's approval (MC8)")
    def pack_approval(self, root: Meeting, info: strawberry.Info) -> PendingApproval | None:
        return _pack_approval(info, root) if _can_manage(info, root.board_id) else None

    @strawberry_django.field(description="Publishing now would be inside the pack notice period (objective O2)")
    def pack_publication_late(self, root: Meeting) -> bool:
        from .services import pack_publication_is_late

        return pack_publication_is_late(root)

    @strawberry_django.field(description="Decision WD2: BLOCK or ALLOW_WITH_REASON")
    def late_pack_policy(self) -> str:
        from apps.core.models import SystemSettings

        return SystemSettings.load().late_pack_policy

    @strawberry_django.field
    def my_rsvp(self, root: Meeting, info: strawberry.Info) -> str | None:
        mine = getattr(root, "_my_attendance", None)
        if mine is None:  # not prefetched by the list resolver (e.g. a single meeting)
            mine = list(root.attendance.filter(user=info.context.request.user)[:1])
        return mine[0].rsvp if mine else None


@strawberry.input
class MeetingInput:
    board_id: strawberry.ID
    title: str
    starts_at: datetime
    ends_at: datetime
    meeting_type: str = "ORDINARY"
    reference: str = ""
    location: str = ""
    virtual_link: str = ""
    classification: str = "RESTRICTED"


@strawberry.input
class MeetingUpdateInput:
    title: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    location: str | None = None
    virtual_link: str | None = None
    status: str | None = None


@strawberry.input
class AgendaItemInput:
    meeting_id: strawberry.ID
    title: str
    order: int = 0
    number: str = ""
    description: str = ""
    item_type: str = "DISCUSSION"
    presenter_id: strawberry.ID | None = None
    duration_minutes: int = 15
    is_confidential: bool = False
    parent_id: strawberry.ID | None = None


@strawberry.input
class ActionItemInput:
    meeting_id: strawberry.ID
    title: str
    owner_id: strawberry.ID
    due_date: date
    description: str = ""
    agenda_item_id: strawberry.ID | None = None
