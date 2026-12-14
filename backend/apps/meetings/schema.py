
import strawberry
from django.db import transaction
from django.db.models import Prefetch, Q
from django.utils import timezone
from strawberry.types import Info

from apps.accounts.models import User
from apps.approvals import services as approvals
from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.permissions import IsAuthenticated, get_user
from apps.core.types import check_choice
from apps.entities.access import (
    assert_board_access,
    assert_can_manage_board,
    managed_board_ids,
    visible_board_ids,
)
from apps.notifications.services import notify, notify_board

from .models import (
    MEETING_STATUSES_SET_BY_WORKFLOW,
    ActionItem,
    AgendaItem,
    Attendance,
    Meeting,
    Minutes,
    MinutesVersion,
)
from .approval_actions import APPROVE_MINUTES, PUBLISH_PACK
from .services import (
    agenda_editable,
    approve_minutes,
    attendance_recordable,
    board_chair_users,
    current_board_memberships,
    meeting_papers,
    minutes_transition_error,
)
from .types import (
    ActionItemInput,
    ActionItemType,
    AgendaItemInput,
    AgendaItemType,
    AttendanceType,
    MeetingInput,
    MeetingType,
    MeetingUpdateInput,
    MinutesType,
)


def _meeting_for(user, meeting_id) -> Meeting:
    m = Meeting.objects.select_related("board").get(pk=meeting_id)
    assert_board_access(user, m.board_id)
    if m.status == Meeting.Status.DRAFT:
        assert_can_manage_board(user, m.board_id)
    return m


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def meetings(
        self, info: Info, board_id: strawberry.ID | None = None, upcoming: bool | None = None, status: str | None = None
    ) -> list[MeetingType]:
        user = get_user(info)
        qs = Meeting.objects.filter(board_id__in=visible_board_ids(user)).select_related("board", "board__entity")
        # Drafts are only visible to the chair/secretary of that board.
        qs = qs.filter(~Q(status=Meeting.Status.DRAFT) | Q(board_id__in=managed_board_ids(user)))
        if board_id:
            qs = qs.filter(board_id=board_id)
        if status:
            qs = qs.filter(status=status)
        now = timezone.now()
        if upcoming is True:
            qs = qs.filter(ends_at__gte=now).order_by("starts_at")
        elif upcoming is False:
            qs = qs.filter(ends_at__lt=now)
        # The user's own RSVP on every row, in one query (MeetingType.my_rsvp).
        mine = Prefetch("attendance", queryset=Attendance.objects.filter(user=user), to_attr="_my_attendance")
        return list(qs.prefetch_related(mine)[:200])

    @strawberry.field(permission_classes=[IsAuthenticated])
    def meeting(self, info: Info, id: strawberry.ID) -> MeetingType:
        user = get_user(info)
        m = _meeting_for(user, id)
        log_event("MEETING_VIEWED", actor=user, obj=m)
        return m

    @strawberry.field(permission_classes=[IsAuthenticated])
    def my_action_items(self, info: Info, include_done: bool = False) -> list[ActionItemType]:
        qs = ActionItem.objects.filter(owner=get_user(info)).select_related("owner")
        if not include_done:
            qs = qs.exclude(status__in=[ActionItem.Status.DONE, ActionItem.Status.CANCELLED])
        return list(qs)

    @strawberry.field(permission_classes=[IsAuthenticated])
    def action_items(self, info: Info, board_id: strawberry.ID | None = None, status: str | None = None) -> list[ActionItemType]:
        user = get_user(info)
        qs = ActionItem.objects.filter(meeting__board_id__in=visible_board_ids(user)).select_related("owner")
        if board_id:
            qs = qs.filter(meeting__board_id=board_id)
        if status:
            qs = qs.filter(status=status)
        return list(qs[:500])


def _assert_agenda_editable(m: Meeting):
    """MC8: the chair approves the agenda with the pack, so it is fixed once the pack is published (S5)."""
    if not agenda_editable(m):
        raise ValidationFailed("The agenda can be changed only before the board pack is published.")


@strawberry.type
class Mutation:
    # ---- Meetings ----------------------------------------------------------
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def create_meeting(self, info: Info, data: MeetingInput) -> MeetingType:
        user = get_user(info)
        assert_can_manage_board(user, data.board_id)
        check_choice(data.meeting_type, Meeting.MeetingType, "meeting_type")
        if data.ends_at <= data.starts_at:
            raise ValidationFailed("Meeting must end after it starts.")
        values = strawberry.asdict(data)
        with transaction.atomic():
            m = Meeting.objects.create(board_id=values.pop("board_id"), created_by=user, **values)
            # Invite every member holding a current seat (started, not ended - S1).
            members = current_board_memberships(m.board_id)
            Attendance.objects.bulk_create(
                [Attendance(meeting=m, user_id=uid) for uid in members.values_list("user_id", flat=True).distinct()],
                ignore_conflicts=True,
            )
        log_event("MEETING_CREATED", actor=user, obj=m)
        return m

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def update_meeting(self, info: Info, id: strawberry.ID, data: MeetingUpdateInput) -> MeetingType:
        user = get_user(info)
        m = Meeting.objects.select_related("board").get(pk=id)
        assert_can_manage_board(user, m.board_id)
        check_choice(data.status, Meeting.Status, "status")
        if m.status in (Meeting.Status.CANCELLED, Meeting.Status.MINUTES_APPROVED):
            raise ValidationFailed(f"This meeting is {Meeting.Status(m.status).label.lower()}; its record can no longer be changed.")
        old = {"status": m.status, "starts_at": m.starts_at, "ends_at": m.ends_at}
        changes = {k: v for k, v in strawberry.asdict(data).items() if v is not None and getattr(m, k) != v}
        new_status = changes.get("status")
        if new_status:
            if new_status in MEETING_STATUSES_SET_BY_WORKFLOW:
                raise ValidationFailed(
                    "Publish the board pack to make the meeting \"Board pack published\"."
                    if new_status == Meeting.Status.PACK_PUBLISHED
                    else "The meeting becomes \"Minutes approved\" when the chair approves its minutes."
                )
            if not m.can_move_to(new_status):
                raise ValidationFailed(f"A meeting cannot move from {Meeting.Status(m.status).label} "
                                       f"to {Meeting.Status(new_status).label}.")
        for k, v in changes.items():
            setattr(m, k, v)
        if m.ends_at <= m.starts_at:  # M03-R1
            raise ValidationFailed("Meeting must end after it starts.")
        m.save()
        log_event("MEETING_UPDATED", actor=user, obj=m, metadata={
            "fields": list(changes),
            **{f"old_{k}": str(v) for k, v in old.items() if k in changes},
        })
        # M03-R4: a change of date, time or status notifies every voting member and the secretary.
        if {"starts_at", "ends_at", "status"} & changes.keys():
            what = "status" if "status" in changes and not {"starts_at", "ends_at"} & changes.keys() else "date or time"
            notify_board(m.board, "MEETING", f"Meeting updated: {m.title}", f"The meeting's {what} has changed.",
                         f"/meetings/{m.id}")
        return m

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def publish_board_pack(self, info: Info, meeting_id: strawberry.ID, reason: str | None = None,
                           late_reason: str | None = None) -> MeetingType:
        """Submit the agenda and pack for the chair's approval (W3, maker-checker MC8, M04-R11).

        Nothing is released yet: the meeting shows "Awaiting approval" and the papers are published
        when the chair approves (or, when the chair is the maker or there is no chair, the Group
        Company Secretary). Objective O2: inside the `pack_notice_days` notice period publication is
        blocked or needs a recorded late reason, as set by decision WD2; checked now and at approval.
        `reason` is the note to the checker; when `late_reason` is omitted it doubles as the late reason.
        """
        user = get_user(info)
        m = Meeting.objects.select_related("board").get(pk=meeting_id)
        assert_can_manage_board(user, m.board_id)
        late_reason = (late_reason if late_reason is not None else reason) or ""
        note = (reason or "").strip() or "Agenda and papers ready for the chair's approval."
        papers = list(meeting_papers(m).values_list("pk", flat=True))
        approvals.submit(user, PUBLISH_PACK, m, {"late_reason": late_reason}, note, documents=papers)
        m.refresh_from_db()
        return m

    # ---- Agenda ------------------------------------------------------------
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def upsert_agenda_item(self, info: Info, data: AgendaItemInput, id: strawberry.ID | None = None) -> AgendaItemType:
        user = get_user(info)
        m = Meeting.objects.get(pk=data.meeting_id)
        assert_can_manage_board(user, m.board_id)
        _assert_agenda_editable(m)
        check_choice(data.item_type, AgendaItem.ItemType, "item_type")
        if data.parent_id and not AgendaItem.objects.filter(pk=data.parent_id, meeting=m, parent__isnull=True).exists():
            raise ValidationFailed("A sub-item must sit under a top-level item of the same meeting.")
        if data.presenter_id and not User.objects.filter(pk=data.presenter_id, is_active=True).exists():
            raise ValidationFailed("The presenter must be an active user.")
        values = strawberry.asdict(data)
        values.pop("meeting_id")
        values["presenter_id"] = values.pop("presenter_id")
        values["parent_id"] = values.pop("parent_id")
        if id:
            item = AgendaItem.objects.get(pk=id, meeting=m)
            for k, v in values.items():
                setattr(item, k, v)
            item.save()
        else:
            item = AgendaItem.objects.create(meeting=m, created_by=user, **values)
        log_event("AGENDA_ITEM_SAVED", actor=user, obj=item)
        return item

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def reorder_agenda(self, info: Info, meeting_id: strawberry.ID, ordered_ids: list[strawberry.ID]) -> list[AgendaItemType]:
        user = get_user(info)
        m = Meeting.objects.get(pk=meeting_id)
        assert_can_manage_board(user, m.board_id)
        _assert_agenda_editable(m)
        with transaction.atomic():
            for idx, item_id in enumerate(ordered_ids):
                AgendaItem.objects.filter(pk=item_id, meeting=m).update(order=idx)
        log_event("AGENDA_REORDERED", actor=user, obj=m, metadata={"order": [str(i) for i in ordered_ids]})
        return list(m.agenda_items.filter(parent__isnull=True).order_by("order"))

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def delete_agenda_item(self, info: Info, id: strawberry.ID) -> bool:
        user = get_user(info)
        item = AgendaItem.objects.select_related("meeting").get(pk=id)
        assert_can_manage_board(user, item.meeting.board_id)
        # S5: once members have received the pack the agenda is a record - it is kept, not destroyed.
        # Before publication it is still a working draft, so an unused item may be removed (logged).
        if item.meeting.pack_published_at or item.meeting.status not in (Meeting.Status.DRAFT, Meeting.Status.SCHEDULED):
            raise ValidationFailed("The board pack has been published, so its agenda items are kept on record.")
        linked = [label for label, rel in (("sub-items", item.children), ("papers", item.documents),
                                            ("resolutions", item.resolutions), ("action items", item.action_items),
                                            ("conflict declarations", item.conflicts)) if rel.exists()]
        if linked:
            raise ValidationFailed(f"This agenda item has {', '.join(linked)} attached; move or remove them first.")
        log_event("AGENDA_ITEM_DELETED", actor=user, obj=item, metadata={"meeting": str(item.meeting_id), "title": item.title})
        item.delete()
        return True

    # ---- Attendance --------------------------------------------------------
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def rsvp(self, info: Info, meeting_id: strawberry.ID, response: str, mode: str = "IN_PERSON", apology_note: str = "") -> AttendanceType:
        user = get_user(info)
        m = _meeting_for(user, meeting_id)
        check_choice(response, Attendance.Rsvp, "response")
        check_choice(mode, Attendance.Mode, "mode")
        att, _ = Attendance.objects.update_or_create(
            meeting=m, user=user, defaults={"rsvp": response, "mode": mode, "apology_note": apology_note}
        )
        log_event("RSVP", actor=user, obj=m, metadata={"response": response})
        return att

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def record_attendance(self, info: Info, meeting_id: strawberry.ID, present_user_ids: list[strawberry.ID]) -> MeetingType:
        """Secretary marks who attended; computes quorum against the board's quorum %."""
        user = get_user(info)
        m = Meeting.objects.select_related("board").get(pk=meeting_id)
        assert_can_manage_board(user, m.board_id)
        # W2 step 6: attendance is recorded at the meeting, and is fixed once the minutes are approved.
        if not attendance_recordable(m):
            raise ValidationFailed("Attendance is recorded once the meeting is in progress, and until its minutes are approved.")
        from apps.entities.access import voting_members

        present = set(map(str, present_user_ids))
        known = set(map(str, User.objects.filter(pk__in=present).values_list("pk", flat=True)))
        if unknown := present - known:
            raise ValidationFailed(f"Unknown attendee: {', '.join(sorted(unknown))}")
        # M03-R5: one record per person. Anyone present without an invitation row gets one now;
        # people without a current seat on the board are recorded as guests.
        seated = set(map(str, current_board_memberships(m.board_id).values_list("user_id", flat=True)))
        existing = set(map(str, m.attendance.values_list("user_id", flat=True)))
        Attendance.objects.bulk_create(
            [Attendance(meeting=m, user_id=uid, is_guest=uid not in seated, created_by=user) for uid in present - existing],
            ignore_conflicts=True,
        )
        for att in m.attendance.all():
            attended = str(att.user_id) in present
            if att.attended != attended:
                att.attended = attended
                att.save(update_fields=["attended", "updated_at"])
        voters = voting_members(m.board)
        total = voters.count()
        attending = voters.filter(user_id__in=present).count()
        m.quorum_confirmed = total > 0 and (attending * 100 / total) >= m.board.quorum_percent
        m.save(update_fields=["quorum_confirmed"])
        log_event("ATTENDANCE_RECORDED", actor=user, obj=m, metadata={"present": attending, "voting_total": total})
        return m

    # ---- Minutes -----------------------------------------------------------
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def save_minutes(self, info: Info, meeting_id: strawberry.ID, content: str) -> MinutesType:
        user = get_user(info)
        m = Meeting.objects.get(pk=meeting_id)
        assert_can_manage_board(user, m.board_id)
        if m.status == Meeting.Status.CANCELLED:
            raise ValidationFailed("A cancelled meeting has no minutes.")
        with transaction.atomic():
            minutes, created = Minutes.objects.select_for_update().get_or_create(
                meeting=m, defaults={"content": content, "created_by": user, "drafted_by": user}
            )
            if not created:
                if minutes.status == Minutes.Status.APPROVED:
                    raise PermissionDenied("Approved minutes are locked. Record amendments in the next meeting's minutes.")
                if minutes.status != Minutes.Status.DRAFT:
                    raise ValidationFailed("Return the minutes to draft before changing the text.")
                if minutes.content == content:
                    return minutes
                if not minutes.versions.exists():
                    # Minutes created before version history: keep their text as the earlier version.
                    MinutesVersion.objects.create(minutes=minutes, version=minutes.version, content=minutes.content,
                                                  saved_by=minutes.drafted_by or minutes.created_by)
                minutes.content = content
                minutes.version += 1
                minutes.drafted_by = user
                minutes.save()
            MinutesVersion.objects.create(minutes=minutes, version=minutes.version, content=content, saved_by=user)
        log_event("MINUTES_SAVED", actor=user, obj=minutes, metadata={"version": minutes.version})
        return minutes

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def set_minutes_status(self, info: Info, meeting_id: strawberry.ID, status: str) -> MinutesType:
        user = get_user(info)
        minutes = Minutes.objects.select_related("meeting", "meeting__board").get(meeting_id=meeting_id)
        assert_can_manage_board(user, minutes.meeting.board_id)
        check_choice(status, Minutes.Status, "status")
        if error := minutes_transition_error(user, minutes, status):
            raise (PermissionDenied if minutes.status == Minutes.Status.APPROVED else ValidationFailed)(error)
        if status == Minutes.Status.APPROVED:
            return approve_minutes(minutes, user)
        previous = minutes.status
        meeting = minutes.meeting
        minutes.status = status
        minutes.save()
        link = f"/meetings/{meeting_id}"
        if status == Minutes.Status.CHAIR_REVIEW:
            for chair in board_chair_users(meeting.board_id):
                notify(chair, "MINUTES", f"Minutes for your review: {meeting.title}",
                       "Draft minutes are waiting for your review.", link)
        elif status == Minutes.Status.CIRCULATED:
            notify_board(meeting.board, "MINUTES", f"Draft minutes circulated: {meeting.title}",
                         "Please review before the next meeting.", link)
        log_event(f"MINUTES_{status}", actor=user, obj=minutes, metadata={
            "from": previous, "to": status, "version": minutes.version})
        return minutes

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def submit_minutes_for_approval(self, info: Info, meeting_id: strawberry.ID, reason: str) -> MinutesType:
        """MC5 with MC-R7: when no current chair may approve the circulated minutes (the chair drafted
        or edited them, or there is no chair), route the approval to the Group Company Secretary, or
        the Group CEO when the GCS drafted them. The minutes are approved when that person approves."""
        user = get_user(info)
        minutes = Minutes.objects.select_related("meeting", "meeting__board").get(meeting_id=meeting_id)
        assert_can_manage_board(user, minutes.meeting.board_id)
        approvals.submit(user, APPROVE_MINUTES, minutes, {}, reason)
        minutes.refresh_from_db()
        return minutes

    # ---- Action items ------------------------------------------------------
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def create_action_item(self, info: Info, data: ActionItemInput) -> ActionItemType:
        user = get_user(info)
        m = Meeting.objects.get(pk=data.meeting_id)
        assert_can_manage_board(user, m.board_id)
        if m.status == Meeting.Status.CANCELLED:
            raise ValidationFailed("The meeting was cancelled, so no actions can be raised from it.")
        # The owner is told about the action and sees its title, so they must be connected to the
        # meeting: a current seat on the board, or on the meeting's attendance list (need to know).
        seated = current_board_memberships(m.board_id).filter(user_id=data.owner_id).exists()
        listed = m.attendance.filter(user_id=data.owner_id).exists()
        if not User.objects.filter(pk=data.owner_id, is_active=True).exists() or not (seated or listed):
            raise ValidationFailed("The owner must hold a seat on this board or be on the meeting's attendance list.")
        if data.agenda_item_id and not AgendaItem.objects.filter(pk=data.agenda_item_id, meeting=m).exists():
            raise ValidationFailed("The agenda item must belong to this meeting.")
        values = strawberry.asdict(data)
        item = ActionItem.objects.create(
            meeting=m, owner_id=values.pop("owner_id"), agenda_item_id=values.pop("agenda_item_id"),
            created_by=user, **{k: v for k, v in values.items() if k != "meeting_id"},
        )
        from apps.notifications.services import notify

        notify(item.owner, "ACTION_ITEM", f"New action: {item.title}", f"Due {item.due_date:%d %B %Y}", "/actions")
        log_event("ACTION_ITEM_CREATED", actor=user, obj=item)
        return item

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def update_action_item(self, info: Info, id: strawberry.ID, status: str | None = None, update_note: str | None = None) -> ActionItemType:
        user = get_user(info)
        item = ActionItem.objects.select_related("meeting").get(pk=id)
        from apps.entities.access import can_manage_board

        if item.owner_id != user.id and not can_manage_board(user, item.meeting.board_id):
            raise PermissionDenied()
        if status:
            check_choice(status, ActionItem.Status, "status")
            item.status = status
            item.completed_at = timezone.now() if status == ActionItem.Status.DONE else None
        if update_note is not None:
            item.update_note = update_note
        item.save()
        log_event("ACTION_ITEM_UPDATED", actor=user, obj=item, metadata={"status": item.status})
        return item
