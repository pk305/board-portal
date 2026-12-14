"""Resolution rules (document 02 M06, document 03 W5).

The GraphQL mutations and the scheduled auto-close task share these functions so
the same guards and outcome rules apply however a resolution is opened or closed.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.models import SystemSettings
from apps.entities.access import can_manage_board, voting_members
from apps.entities.models import BoardMembership

from .models import Resolution, Vote

LAPSED_NOTE = "Lapsed"
QUORUM_NOTE = "Not passed: the meeting's quorum was not confirmed (decision WD1)."


@dataclass
class Tally:
    eligible: int
    votes_for: int
    against: int
    abstain: int
    not_voted: int
    percent_for: float
    passed: bool
    quorum_blocked: bool = False


# --------------------------------------------------------------------------- eligibility

def _live_eligible_user_ids(resolution: Resolution):
    """M06-R1: current voting members minus anyone recused from the linked agenda item."""
    qs = voting_members(resolution.board)
    if resolution.agenda_item_id:
        qs = qs.exclude(user__in=resolution.agenda_item.recused_users.all())
    return qs.values("user_id")


def eligible_users(resolution: Resolution):
    """Users who may vote. Fixed at opening (snapshot); live while still a draft."""
    User = get_user_model()
    if resolution.voters_snapshot_at:
        return resolution.eligible_voters.all()
    return User.objects.filter(pk__in=_live_eligible_user_ids(resolution))


def is_eligible(resolution: Resolution, user) -> bool:
    return bool(getattr(user, "is_authenticated", False)) and eligible_users(resolution).filter(pk=user.pk).exists()


def filter_eligible(resolutions, user) -> list[Resolution]:
    """The resolutions in `resolutions` (a QuerySet) that `user` may vote on: bulk ``is_eligible``.

    Snapshotted resolutions (every opened one) are filtered in SQL; the rare ones
    without a snapshot fall back to the live rule one by one.
    """
    if not getattr(user, "is_authenticated", False):
        return []
    snapshotted = resolutions.filter(voters_snapshot_at__isnull=False, eligible_voters=user)
    live = [r for r in resolutions.filter(voters_snapshot_at__isnull=True) if is_eligible(r, user)]
    return [*snapshotted, *live]


def eligible_voters(resolution: Resolution):
    """Compatibility shim: memberships of the eligible users, for ``.filter(user=...)`` checks.

    Prefer ``is_eligible``/``eligible_users``; this is kept for callers outside the app.
    """
    return BoardMembership.objects.filter(board_id=resolution.board_id, user__in=eligible_users(resolution))


def snapshot_eligible_voters(resolution: Resolution):
    ids = list(_live_eligible_user_ids(resolution).values_list("user_id", flat=True).distinct())
    resolution.eligible_voters.set(ids)
    resolution.voters_snapshot_at = timezone.now()
    resolution.save(update_fields=["voters_snapshot_at"])


# --------------------------------------------------------------------------- tally

def quorum_blocks(resolution: Resolution, cfg: SystemSettings | None = None) -> bool:
    """WD1: an in-meeting resolution cannot pass unless the meeting's quorum was confirmed."""
    if resolution.method != Resolution.Method.IN_MEETING:
        return False
    cfg = cfg or SystemSettings.load()
    if not cfg.in_meeting_vote_requires_quorum:
        return False
    return not (resolution.meeting_id and resolution.meeting.quorum_confirmed)


def tally(resolution: Resolution) -> Tally:
    eligible = eligible_users(resolution).count()
    votes = resolution.votes.all()
    f = votes.filter(choice=Vote.Choice.FOR).count()
    a = votes.filter(choice=Vote.Choice.AGAINST).count()
    ab = votes.filter(choice=Vote.Choice.ABSTAIN).count()
    if resolution.method == Resolution.Method.CIRCULAR:
        # M06-R4: written resolutions need the threshold of ALL eligible members.
        base = eligible
    else:
        base = f + a  # M06-R3: abstentions not counted in meeting/electronic votes
    pct = (f * 100 / base) if base else 0.0
    threshold_met = base > 0 and pct >= resolution.threshold_percent
    if resolution.status in {Resolution.Status.PASSED, Resolution.Status.FAILED}:
        # Closed: the recorded outcome stands even if settings change later.
        passed = resolution.status == Resolution.Status.PASSED
        blocked = threshold_met and not passed and resolution.outcome_note.startswith(QUORUM_NOTE)
        return Tally(eligible=eligible, votes_for=f, against=a, abstain=ab, not_voted=max(eligible - f - a - ab, 0),
                     percent_for=round(pct, 2), passed=passed, quorum_blocked=blocked)
    blocked = threshold_met and quorum_blocks(resolution)
    return Tally(eligible=eligible, votes_for=f, against=a, abstain=ab, not_voted=max(eligible - f - a - ab, 0),
                 percent_for=round(pct, 2), passed=threshold_met and not blocked, quorum_blocked=blocked)


# --------------------------------------------------------------------------- guards

def circular_deadline(resolution: Resolution, cfg: SystemSettings | None = None) -> datetime | None:
    """WD3: the moment an open circular resolution lapses."""
    if resolution.method != Resolution.Method.CIRCULAR or not resolution.opens_at:
        return None
    cfg = cfg or SystemSettings.load()
    return resolution.opens_at + timedelta(days=cfg.circular_resolution_max_days)


def method_disabled_reason(method: str, cfg: SystemSettings | None = None) -> str | None:
    """D3: electronic votes and circular resolutions can be switched off."""
    cfg = cfg or SystemSettings.load()
    if method == Resolution.Method.ELECTRONIC and not cfg.electronic_votes_allowed:
        return "Electronic votes are switched off in the system settings (decision D3)."
    if method == Resolution.Method.CIRCULAR and not cfg.circular_resolutions_allowed:
        return "Circular resolutions are switched off in the system settings (decision D3)."
    return None


def _is_drafter(resolution: Resolution, user) -> bool:
    return resolution.created_by_id is not None and resolution.created_by_id == user.pk


def is_drafter(resolution: Resolution, user) -> bool:
    return _is_drafter(resolution, user)


def open_state_error(resolution: Resolution) -> str | None:
    """Why voting cannot open on this resolution, whoever asks (M06-R6, D3, M06-R1)."""
    if resolution.status != Resolution.Status.DRAFT:
        return "Only draft resolutions can be opened."
    reason = method_disabled_reason(resolution.method)
    if reason:
        return reason
    if not _live_eligible_user_ids(resolution).exists():
        return "There are no eligible voters on this board."
    return None


def withdraw_state_error(resolution: Resolution) -> str | None:
    if resolution.status in {Resolution.Status.PASSED, Resolution.Status.FAILED}:
        return "Closed resolutions cannot be withdrawn."
    if resolution.status == Resolution.Status.WITHDRAWN:
        return "This resolution has already been withdrawn."
    return None


def _pending_mc9(resolution: Resolution, code: str):
    from apps.approvals.services import pending_request_for

    return pending_request_for(resolution, code)


def open_blocked_reason(resolution: Resolution, user, direct: bool = False) -> str | None:
    """Why `user` cannot open voting. MC9: the drafter submits the opening for approval instead
    of opening it (`direct=False` asks "may they open or submit?", `direct=True` "may they open now?")."""
    from .approval_actions import OPEN_VOTING

    if not can_manage_board(user, resolution.board_id):
        return "Only the chair or secretary of this board can open voting."
    if direct and _is_drafter(resolution, user):
        return "You drafted this resolution, so another chair or secretary must open voting (MC9)."
    if reason := open_state_error(resolution):
        return reason
    if direct and _pending_mc9(resolution, OPEN_VOTING) is not None:
        return "The drafter's request to open voting is awaiting approval; approve or reject it in Approvals."
    return None


def close_blocked_reason(resolution: Resolution, user) -> str | None:
    if not can_manage_board(user, resolution.board_id):
        return "Only the chair or secretary of this board can close voting."
    if resolution.status != Resolution.Status.OPEN:
        return "Voting is not open."
    return None


def withdraw_blocked_reason(resolution: Resolution, user, direct: bool = False) -> str | None:
    from .approval_actions import WITHDRAW

    if not can_manage_board(user, resolution.board_id):
        return "Only the chair or secretary of this board can withdraw a resolution."
    if reason := withdraw_state_error(resolution):
        return reason
    if direct and _is_drafter(resolution, user):
        return "You drafted this resolution, so another chair or secretary must withdraw it (MC9)."
    if direct and _pending_mc9(resolution, WITHDRAW) is not None:
        return "The drafter's request to withdraw is awaiting approval; approve or reject it in Approvals."
    return None


def _raise(reason: str):
    if reason.startswith("Only the chair") or "(MC9)" in reason:
        raise PermissionDenied(reason)
    raise ValidationFailed(reason)


# --------------------------------------------------------------------------- recipients

def current_board_users(board):
    """Everyone holding a current seat (any position, voting or not) with an active account."""
    today = timezone.localdate()
    User = get_user_model()
    seats = BoardMembership.objects.filter(board=board, start_date__lte=today).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today))
    return User.objects.filter(pk__in=seats.values("user_id"), is_active=True)


def _notify_users(users, title: str, body: str, link: str):
    from apps.notifications.services import notify

    for u in users:
        if u.is_active:
            notify(u, "VOTE", title, body, link)


# --------------------------------------------------------------------------- actions

def apply_open(r: Resolution, actor, closes_at: datetime | None = None, audit: dict | None = None) -> None:
    """Open voting on a locked resolution: state rules, closing time (WD3), voter snapshot (M06-R1, W5 step 4)."""
    if reason := open_state_error(r):
        raise ValidationFailed(reason)
    now = timezone.now()
    closes_at = closes_at or r.closes_at
    if r.method == Resolution.Method.CIRCULAR:
        cfg = SystemSettings.load()
        limit = now + timedelta(days=cfg.circular_resolution_max_days)
        if closes_at is None:
            closes_at = limit
        elif closes_at > limit:
            raise ValidationFailed(f"A circular resolution may stay open for at most "
                                   f"{cfg.circular_resolution_max_days} days (decision WD3).")
    if closes_at is not None and closes_at <= now:
        raise ValidationFailed("The closing time must be in the future.")
    r.status = Resolution.Status.OPEN
    r.opens_at = now
    r.closes_at = closes_at
    r.save(update_fields=["status", "opens_at", "closes_at", "updated_at"])
    snapshot_eligible_voters(r)
    log_event("VOTING_OPENED", actor=actor, obj=r, metadata={"eligible": r.eligible_voters.count(), **(audit or {})})
    # W5 step 3: only the eligible (non-recused) voters are asked to vote.
    _notify_users(r.eligible_voters.all(), f"Your vote is requested: {r.reference}", r.title, f"/resolutions/{r.id}")


def open_voting(resolution: Resolution, user, closes_at: datetime | None = None) -> Resolution:
    """A chair or secretary who did not draft the resolution opens voting directly (MC9 is met:
    the drafter and the opener differ). The drafter goes through the MC9_OPEN_VOTING request."""
    with transaction.atomic():
        r = Resolution.objects.select_for_update(of=("self",)).select_related("board").get(pk=resolution.pk)
        reason = open_blocked_reason(r, user, direct=True)
        if reason:
            _raise(reason)
        apply_open(r, user, closes_at)
    resolution.refresh_from_db()
    return resolution


def close(resolution: Resolution, actor=None, outcome_note: str = "", lapsed: bool = False) -> Tally:
    """Apply the threshold, record PASSED/FAILED, audit and notify all board members.

    ``lapsed`` (WD3) records FAILED with the outcome note "Lapsed": document 02 M06
    lists only draft/open/passed/failed/withdrawn statuses, so there is no LAPSED status.
    """
    with transaction.atomic():
        r = Resolution.objects.select_for_update(of=("self",)).select_related("board", "meeting").get(pk=resolution.pk)
        if r.status != Resolution.Status.OPEN:
            raise ValidationFailed("Voting is not open.")
        t = tally(r)
        notes = []
        if lapsed:
            t.passed = False
            days = SystemSettings.load().circular_resolution_max_days
            notes.append(f"{LAPSED_NOTE}: not completed within {days} days of opening (decision WD3).")
        elif t.quorum_blocked:
            notes.append(QUORUM_NOTE)
        if outcome_note:
            notes.append(outcome_note)
        r.status = Resolution.Status.PASSED if t.passed else Resolution.Status.FAILED
        r.closed_at = timezone.now()
        r.outcome_note = " ".join(notes)
        r.save(update_fields=["status", "closed_at", "outcome_note", "updated_at"])
        log_event("RESOLUTION_LAPSED" if lapsed else "VOTING_CLOSED", actor=actor, obj=r,
                  metadata={**t.__dict__, "automatic": actor is None})
        # M06: results for all members once it closes (directors, observers, invitees).
        _notify_users(current_board_users(r.board), f"Resolution {r.status.lower()}: {r.reference}", r.title,
                      f"/resolutions/{r.id}")
    resolution.refresh_from_db()
    return t


def apply_withdraw(r: Resolution, actor, reason: str, audit: dict | None = None) -> None:
    if blocked := withdraw_state_error(r):
        raise ValidationFailed(blocked)
    r.status = Resolution.Status.WITHDRAWN
    r.outcome_note = reason.strip()
    r.closed_at = timezone.now()
    r.save(update_fields=["status", "outcome_note", "closed_at", "updated_at"])
    log_event("RESOLUTION_WITHDRAWN", actor=actor, obj=r, metadata={"reason": r.outcome_note, **(audit or {})})


def withdraw(resolution: Resolution, user, reason: str) -> Resolution:
    if not reason.strip():
        raise ValidationFailed("A reason is required to withdraw a resolution.")
    with transaction.atomic():
        r = Resolution.objects.select_for_update().get(pk=resolution.pk)
        blocked = withdraw_blocked_reason(r, user, direct=True)
        if blocked:
            _raise(blocked)
        apply_withdraw(r, user, reason)
    resolution.refresh_from_db()
    return resolution


def close_due_resolutions(now: datetime | None = None) -> int:
    """W5 auto-close: close OPEN resolutions past closes_at; lapse circulars past the WD3 limit."""
    now = now or timezone.now()
    cfg = SystemSettings.load()
    lapse_before = now - timedelta(days=cfg.circular_resolution_max_days)
    due = Resolution.objects.filter(status=Resolution.Status.OPEN).filter(
        Q(closes_at__lte=now) | Q(method=Resolution.Method.CIRCULAR, opens_at__lte=lapse_before))
    closed = 0
    for r in due:
        lapsed = not (r.closes_at and r.closes_at <= now)
        try:
            close(r, actor=None, lapsed=lapsed)
            closed += 1
        except ValidationFailed:
            continue  # closed concurrently by a chair/secretary
    return closed
