"""Business rules for meetings (M03, W2) and minutes (M05, W6) shared by the API and its types."""
from datetime import timedelta

from django.db.models import Q, QuerySet
from django.utils import timezone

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


def minutes_next_statuses(user, minutes: Minutes) -> list[str]:
    return [s for s in MINUTES_TRANSITIONS.get(minutes.status, ()) if minutes_transition_error(user, minutes, s) is None]
