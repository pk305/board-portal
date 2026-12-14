"""Business rules for meetings (M03, W2) and minutes (M05, W6) shared by the API, its types and
the maker-checker actions MC5 and MC8 (approval_actions.py)."""
import hashlib
from datetime import timedelta

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.audit.services import log_event
from apps.core.models import SystemSettings
from apps.entities.access import can_manage_board, voting_members
from apps.entities.models import BoardMembership

from .models import MINUTES_TRANSITIONS, AgendaItem, Meeting, Minutes


def current_board_memberships(board_id) -> QuerySet:
    """Seats held today: started and not yet ended (S1)."""
    today = timezone.localdate()
    return BoardMembership.objects.filter(board_id=board_id, start_date__lte=today).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today)
    )


def board_chair_users(board_id):
    return [m.user for m in current_board_memberships(board_id).filter(position=BoardMembership.Position.CHAIR)
            .select_related("user") if m.user.is_active]


def is_board_chair(user, board_id) -> bool:
    return current_board_memberships(board_id).filter(user=user, position=BoardMembership.Position.CHAIR).exists()


# ---- Agenda confidentiality (M03-R6) ------------------------------------------

def _agenda_filter(user, meeting: Meeting, cache: dict | None = None) -> Q | None:
    """None when the user sees every item; otherwise a Q selecting the items they may see."""
    key = ("agenda_filter", meeting.pk)
    if cache is not None and key in cache:
        return cache[key]
    if can_manage_board(user, meeting.board_id) or getattr(user, "role", None) == "AUDITOR":
        # Auditors read every board and paper (documents 01/02; confirmed 11 December 2026).
        result = None
    else:
        result = ~Q(recused_users=user)
        if not voting_members(meeting.board).filter(user=user).exists():
            result &= Q(is_confidential=False)
    if cache is not None:
        cache[key] = result
    return result


def visible_agenda_items(user, meeting: Meeting, qs: QuerySet | None = None, cache: dict | None = None) -> QuerySet:
    """Confidential items only for voting members; items hidden from the members recused from them.

    Board managers (chair or secretary seat) and auditors see the whole agenda.
    """
    qs = qs if qs is not None else AgendaItem.objects.filter(meeting=meeting)
    flt = _agenda_filter(user, meeting, cache)
    return qs if flt is None else qs.filter(flt).distinct()


# ---- Meeting status (M03-R2, W2) ---------------------------------------------

def pack_publication_is_late(meeting: Meeting, settings: SystemSettings | None = None, now=None) -> bool:
    """Objective O2: the pack should be out at least `pack_notice_days` before the meeting starts."""
    settings = settings or SystemSettings.load()
    now = now or timezone.now()
    return meeting.starts_at - now < timedelta(days=settings.pack_notice_days)


def pack_publication_error(meeting: Meeting, late_reason: str = "", settings: SystemSettings | None = None,
                           now=None) -> str | None:
    """Why the pack cannot be published now (M04-R2, W2, objective O2 / decision WD2), or None.

    Checked when the secretary submits the pack (MC8) and again when the chair approves it,
    because the meeting may have moved into the notice period meanwhile."""
    settings = settings or SystemSettings.load()
    if not meeting.can_move_to(Meeting.Status.PACK_PUBLISHED):
        return ("Schedule the meeting before publishing its pack." if meeting.status == Meeting.Status.DRAFT
                else f"The pack cannot be published while the meeting is {Meeting.Status(meeting.status).label.lower()}.")
    if not meeting.agenda_items.exists():
        return "Add at least one agenda item before publishing the pack."
    if pack_publication_is_late(meeting, settings, now):
        if settings.late_pack_policy == SystemSettings.LatePackPolicy.BLOCK:
            return (f"Board packs must be published at least {settings.pack_notice_days} days "
                    "before the meeting. Reschedule the meeting or ask the Group Company Secretary.")
        if not (late_reason or "").strip():
            return (f"The meeting is less than {settings.pack_notice_days} days away. "
                    "Give the reason for publishing the pack late.")
    return None


def meeting_papers(meeting: Meeting) -> QuerySet:
    """The papers in the pack: live documents filed against the meeting or one of its agenda items."""
    from apps.documents.models import Document

    return Document.objects.alive().filter(Q(meeting=meeting) | Q(agenda_item__meeting=meeting)).distinct()


def publish_pack(meeting: Meeting, actor, late_reason: str = "", audit: dict | None = None) -> Meeting:
    """Release the papers to members (W3 steps 4-5). Raises ValidationFailed if the rules are not met."""
    from apps.core.errors import ValidationFailed
    from apps.notifications.services import notify_board

    settings = SystemSettings.load()
    late_reason = (late_reason or "").strip()
    if error := pack_publication_error(meeting, late_reason, settings):
        raise ValidationFailed(error)
    late = pack_publication_is_late(meeting, settings)
    meeting.status = Meeting.Status.PACK_PUBLISHED
    meeting.pack_published_at = timezone.now()
    meeting.late_publication_reason = late_reason if late else ""
    meeting.save(update_fields=["status", "pack_published_at", "late_publication_reason", "updated_at"])
    log_event("BOARD_PACK_PUBLISHED", actor=actor, obj=meeting, metadata={
        "late": late, "notice_days": settings.pack_notice_days, **({"reason": late_reason} if late else {}),
        **(audit or {}),
    })
    notify_board(meeting.board, "BOARD_PACK", f"Board pack available: {meeting.title}",
                 f"Papers for the meeting on {timezone.localtime(meeting.starts_at):%d %B %Y} are ready.",
                 f"/meetings/{meeting.id}")
    return meeting


# ---- Minutes (M05, W6) --------------------------------------------------------

def minutes_drafter_ids(minutes: Minutes) -> set:
    """Everyone who wrote the minutes: the first drafter, the last editor and every saved version's author."""
    ids = {minutes.created_by_id, minutes.drafted_by_id}
    ids |= set(minutes.versions.values_list("saved_by_id", flat=True))
    ids.discard(None)
    return ids


def minutes_transition_error(user, minutes: Minutes, status: str) -> str | None:
    """Why `user` cannot move the minutes to `status`, or None when they can."""
    meeting = minutes.meeting
    if minutes.status == Minutes.Status.APPROVED:
        return "Approved minutes are locked. Record corrections in the next meeting's minutes."
    if not can_manage_board(user, meeting.board_id):
        return "Only the chair or secretary of this board can route the minutes."
    if not minutes.can_move_to(status):
        return (f"Minutes cannot move from {Minutes.Status(minutes.status).label} "
                f"to {Minutes.Status(status).label}.")
    if status == Minutes.Status.APPROVED:
        if not is_board_chair(user, meeting.board_id):
            return "Only the chair of the board can approve the minutes."
        if user.id in minutes_drafter_ids(minutes):
            return "The person who drafted the minutes cannot approve them (rule MC5)."
        if meeting.status != Meeting.Status.CONCLUDED:
            return "The meeting must be concluded before its minutes are approved."
    return None


def minutes_chair_approvers(minutes: Minutes) -> list:
    """Current chairs who may approve these minutes: never someone who drafted or edited them (MC5)."""
    drafters = minutes_drafter_ids(minutes)
    return [u for u in board_chair_users(minutes.meeting.board_id) if u.pk not in drafters]


def minutes_need_escalated_approval(minutes: Minutes) -> bool:
    """MC-R7: circulated minutes of a concluded meeting that no current chair may approve
    (the only chair drafted or edited them, or the board has no chair)."""
    return (minutes.status == Minutes.Status.CIRCULATED
            and minutes.meeting.status == Meeting.Status.CONCLUDED
            and not minutes_chair_approvers(minutes))


def approve_minutes(minutes: Minutes, actor, audit: dict | None = None) -> Minutes:
    """Lock the minutes with a fingerprint and close the meeting (M05-R2, M05-R3). Callers check who may."""
    from apps.notifications.services import notify_board

    meeting = minutes.meeting
    previous = minutes.status
    with transaction.atomic():
        minutes.status = Minutes.Status.APPROVED
        minutes.approved_at = timezone.now()
        minutes.approved_by = actor
        minutes.content_sha256 = hashlib.sha256(minutes.content.encode()).hexdigest()
        meeting.status = Meeting.Status.MINUTES_APPROVED
        meeting.save(update_fields=["status", "updated_at"])
        minutes.save()
    notify_board(meeting.board, "MEETING", f"Minutes approved: {meeting.title}",
                 "The minutes have been approved and the meeting is closed.", f"/meetings/{meeting.id}")
    log_event("MINUTES_APPROVED", actor=actor, obj=minutes, metadata={
        "from": previous, "to": Minutes.Status.APPROVED, "version": minutes.version,
        "sha256": minutes.content_sha256, "meeting_status": meeting.status, **(audit or {}),
    })
    return minutes


def minutes_next_statuses(user, minutes: Minutes) -> list[str]:
    return [s for s in MINUTES_TRANSITIONS.get(minutes.status, ()) if minutes_transition_error(user, minutes, s) is None]


# ---- Agenda and attendance windows (MC8, W2) ---------------------------------------

def agenda_editable(meeting) -> bool:
    """The agenda is a working draft until the pack is published; the chair approved it with the pack (MC8)."""
    return not meeting.pack_published_at and meeting.status in (Meeting.Status.DRAFT, Meeting.Status.SCHEDULED)


def attendance_recordable(meeting) -> bool:
    """W2 step 6: attendance is recorded at the meeting and is fixed once the minutes are approved."""
    return meeting.status in (Meeting.Status.IN_PROGRESS, Meeting.Status.CONCLUDED)
