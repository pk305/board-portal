"""MC3 maker-checker actions: appoint, change or retire a board member (doc 02 M02-R6, MC3).

Maker: a company secretary who manages that board (COMPANY_SECRETARY role with the
chair or secretary seat), or anyone holding the Group Company Secretary designation.

Checker: a current chair of that board, or the Group Company Secretary. Never the
maker (engine, MC-R1) and never the person whose seat it is (`conflicted_user_ids`).
So a change to the chair's own seat goes to the Group Company Secretary; when the GCS
is the maker as well, nobody named is left and the engine routes it to the Group CEO
(MC-R7).

Seat rules (M02-R1, M02-R3 and "one chair at a time") are checked when the change is
submitted and again when it is applied, because other seats may have changed meanwhile.
"""
import uuid
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from apps.accounts.designations import Designation, has_designation, users_with_designation
from apps.approvals.registry import ApprovalAction, register
from apps.audit.services import log_event
from apps.core.errors import ValidationFailed
from apps.core.permissions import Role

from .access import can_manage_board
from .models import Board, BoardMembership

P = BoardMembership.Position

APPOINT = "MC3_APPOINT_MEMBER"
CHANGE = "MC3_CHANGE_MEMBERSHIP"
RETIRE = "MC3_RETIRE_MEMBER"
CODES = (APPOINT, CHANGE, RETIRE)


# ---- who ------------------------------------------------------------------------

def may_propose_member_changes(user, board_id) -> bool:
    """MC3 maker: the company secretary of that board, or the Group Company Secretary."""
    if user is None or not getattr(user, "is_authenticated", False) or not user.is_active:
        return False
    if has_designation(user, Designation.GROUP_COMPANY_SECRETARY):
        return True
    return user.role == Role.COMPANY_SECRETARY and can_manage_board(user, board_id)


def current_chair_ids(board_id) -> list:
    today = timezone.localdate()
    return list(BoardMembership.objects.filter(board_id=board_id, position=P.CHAIR, start_date__lte=today,
                                               user__is_active=True)
                .filter(Q(end_date__isnull=True) | Q(end_date__gte=today)).values_list("user_id", flat=True))


def _mc3_checkers(board_id):
    User = get_user_model()
    gcs = users_with_designation(Designation.GROUP_COMPANY_SECRETARY).values("pk")
    return User.objects.filter(Q(pk__in=current_chair_ids(board_id)) | Q(pk__in=gcs), is_active=True).distinct()


# ---- seat rules -------------------------------------------------------------------

def _date(value, label, default=None) -> date | None:
    if value in (None, ""):
        return default
    if isinstance(value, date):
        return value
    parsed = parse_date(str(value))
    if parsed is None:
        raise ValidationFailed(f"{label} is not a valid date.")
    return parsed


def _overlapping(qs, start: date, end: date | None):
    """Seats whose term [start_date, end_date] overlaps [start, end] (open ends are 'for ever')."""
    qs = qs.filter(Q(end_date__isnull=True) | Q(end_date__gte=start))
    if end is not None:
        qs = qs.filter(start_date__lte=end)
    return qs


def check_seat_rules(board: Board, user_id, position: str, start: date, end: date | None, exclude_ids=()):
    """Raise ValidationFailed unless a seat for `user_id` from `start` to `end` fits the board's seats."""
    if not board.is_active:
        raise ValidationFailed("This board is inactive; its seats cannot change.")
    if position not in P.values:
        raise ValidationFailed(f"Invalid position: {position}.")
    if end is not None and end < start:
        raise ValidationFailed("End date cannot be before start date.")  # M02-R3
    seats = BoardMembership.objects.filter(board=board).exclude(pk__in=list(exclude_ids))
    if _overlapping(seats.filter(user_id=user_id), start, end).exists():
        raise ValidationFailed("This person already holds a seat on this board for those dates. "
                               "Change or retire that seat instead.")
    if position == P.CHAIR:
        other = _overlapping(seats.filter(position=P.CHAIR), start, end).select_related("user").first()
        if other is not None:
            raise ValidationFailed(
                f"The board already has a chair for those dates ({other.user.get_full_name() or other.user.email}). "
                "A board has one chair at a time: retire the current chair first, or start the new term "
                "after theirs ends.")


def _person_label(user) -> str:
    return f"{user.get_full_name() or user.email}" if user else ""


def _yes_no(v) -> str:
    return "Voting" if v else "Non-voting"


def _position_label(code) -> str:
    return P(code).label if code in P.values else (code or "")


class _MC3(ApprovalAction):
    rule = "MC3"

    def eligible_checkers(self, req):
        return _mc3_checkers(req.board_id)

    def _audit(self, event, req, checker, obj, extra=None):
        log_event(event, actor=checker, obj=obj, metadata={
            "maker": req.maker.email, "approval_request": str(req.pk), "rule": "MC3", **(extra or {})})


@register
class AppointMember(_MC3):
    code = APPOINT
    title = "Appoint a board member"
    model = Board
    effect_note = "On approval the seat is created; the person sees this board's papers from the start date."

    def can_submit(self, user, target) -> bool:
        return target is not None and may_propose_member_changes(user, target.pk)

    def board_for(self, target, payload):
        return target

    def target_key(self, target, payload):
        return f"entities.board:{target.pk}:appoint:{payload['user_id']}"

    def target_label(self, target, payload):
        person = get_user_model().objects.filter(pk=payload["user_id"]).first()
        return f"{_person_label(person)}, {target.name}"

    def snapshot(self, target) -> dict:
        return {"is_active": target.is_active}

    def conflicted_user_ids(self, req) -> set:
        return {self._uid(req.payload.get("user_id"))} - {None}

    @staticmethod
    def _uid(value):
        try:
            return uuid.UUID(str(value))
        except (TypeError, ValueError):
            return None

    def validate(self, maker, target, payload):
        User = get_user_model()
        uid = self._uid(payload.get("user_id"))
        person = User.objects.filter(pk=uid).first() if uid else None
        if person is None:
            raise ValidationFailed("Choose the person to appoint.")
        if not person.is_active:
            raise ValidationFailed("Only active users can be appointed.")
        position = payload.get("position") or P.MEMBER
        start = _date(payload.get("start_date"), "Start date", timezone.localdate())
        end = _date(payload.get("end_date"), "End date")
        check_seat_rules(target, person.pk, position, start, end)
        is_voting = bool(payload.get("is_voting", True))
        return {
            "user_id": str(person.pk), "position": position, "is_voting": is_voting,
            "start_date": start.isoformat(), "end_date": end.isoformat() if end else None,
            "appointment_reference": (payload.get("appointment_reference") or "").strip()[:120],
        }

    def describe(self, req):
        p = req.payload
        person = get_user_model().objects.filter(pk=p.get("user_id")).first()
        board = req.board
        return [
            ("Board", None, board.name if board else ""),
            ("Person", None, _person_label(person)),
            ("Position", None, _position_label(p.get("position"))),
            ("Voting right", None, _yes_no(p.get("is_voting"))),
            ("Start date", None, p.get("start_date")),
            ("End date", None, p.get("end_date") or "Open-ended"),
            ("Appointment reference", None, p.get("appointment_reference") or ""),
        ]

    def apply(self, req, checker):
        board = Board.objects.select_for_update().get(pk=req.object_id)
        data = self.validate(req.maker, board, dict(req.payload))  # seats may have changed: raises -> FAILED
        m = BoardMembership.objects.create(
            board=board, user_id=data["user_id"], position=data["position"], is_voting=data["is_voting"],
            start_date=_date(data["start_date"], "Start date"), end_date=_date(data["end_date"], "End date"),
            appointment_reference=data["appointment_reference"], created_by=req.maker,
        )
        self._audit("MEMBER_APPOINTED", req, checker, m, {"position": m.position, "is_voting": m.is_voting,
                                                          "start_date": data["start_date"]})
        return {"message": f"{_person_label(m.user)} appointed as {_position_label(m.position).lower()}."}


class _SeatAction(_MC3):
    model = BoardMembership

    def can_submit(self, user, target) -> bool:
        return target is not None and may_propose_member_changes(user, target.board_id)

    def board_for(self, target, payload):
        return target.board

    def target_label(self, target, payload):
        return f"{_person_label(target.user)}, {target.board.name} ({_position_label(target.position).lower()})"

    def snapshot(self, target) -> dict:
        return {"position": target.position, "is_voting": target.is_voting,
                "start_date": target.start_date, "end_date": target.end_date}

    def conflicted_user_ids(self, req) -> set:
        target = req.target
        return {target.user_id} if target is not None else set()

    @staticmethod
    def _assert_not_ended(target):
        if target.end_date is not None and target.end_date < timezone.localdate():
            raise ValidationFailed("This seat has already ended.")


@register
class ChangeMembership(_SeatAction):
    code = CHANGE
    title = "Change a board member's position or voting right"
    effect_note = ("On approval the current term ends the day before the effective date and a new term "
                   "starts with the new position or voting right, so the record shows who held which seat when.")

    def validate(self, maker, target, payload):
        self._assert_not_ended(target)
        position = payload.get("position") or target.position
        is_voting = target.is_voting if payload.get("is_voting") is None else bool(payload.get("is_voting"))
        if position == target.position and is_voting == target.is_voting:
            raise ValidationFailed("Nothing to change: the position and voting right are the same.")
        today = timezone.localdate()
        effective = _date(payload.get("effective_date"), "Effective date", today)
        if effective < today:
            raise ValidationFailed("The effective date cannot be in the past.")
        if target.end_date is not None and effective > target.end_date:
            raise ValidationFailed("The effective date is after this term ends.")
        start = max(effective, target.start_date)
        check_seat_rules(target.board, target.user_id, position, start, target.end_date, exclude_ids=[target.pk])
        return {"position": position, "is_voting": is_voting, "effective_date": start.isoformat()}

    def describe(self, req):
        p, b = req.payload, req.before
        return [
            ("Position", _position_label(b.get("position")), _position_label(p.get("position"))),
            ("Voting right", _yes_no(b.get("is_voting")), _yes_no(p.get("is_voting"))),
            ("Effective from", None, p.get("effective_date")),
        ]

    def apply(self, req, checker):
        m = BoardMembership.objects.select_for_update().select_related("board", "user").get(pk=req.object_id)
        data = self.validate(req.maker, m, dict(req.payload))
        effective = _date(data["effective_date"], "Effective date")
        old = {"position": m.position, "is_voting": m.is_voting}
        if effective <= m.start_date:
            # The term has not started yet (or starts today): correct it in place.
            m.position, m.is_voting = data["position"], data["is_voting"]
            m.save(update_fields=["position", "is_voting", "updated_at"])
            seat = m
        else:
            # Keep history: end the old term the day before, start a new one (M02-R1, M02-R3).
            end = m.end_date
            m.end_date = effective - timedelta(days=1)
            m.save(update_fields=["end_date", "updated_at"])
            seat = BoardMembership.objects.create(
                board=m.board, user=m.user, position=data["position"], is_voting=data["is_voting"],
                start_date=effective, end_date=end, appointment_reference=m.appointment_reference,
                regulator_approved_on=m.regulator_approved_on, created_by=req.maker,
            )
        self._audit("MEMBER_SEAT_CHANGED", req, checker, seat, {
            "from": old, "to": {"position": seat.position, "is_voting": seat.is_voting},
            "effective_date": data["effective_date"], "previous_term": str(m.pk)})
        return {"message": f"Seat changed for {_person_label(m.user)} from {data['effective_date']}."}


@register
class RetireMember(_SeatAction):
    code = RETIRE
    title = "Retire a board member"
    effect_note = "On approval the term ends on the end date; access to this board's papers stops the next day."

    def validate(self, maker, target, payload):
        self._assert_not_ended(target)
        end = _date(payload.get("end_date"), "End date", timezone.localdate())
        if end < target.start_date:
            raise ValidationFailed("End date cannot be before start date.")  # M02-R3
        if target.end_date == end:
            raise ValidationFailed("The seat already ends on that date.")
        return {"end_date": end.isoformat()}

    def describe(self, req):
        return [("Term ends", req.before.get("end_date") or "Open-ended", req.payload.get("end_date"))]

    def apply(self, req, checker):
        m = BoardMembership.objects.select_for_update().select_related("user").get(pk=req.object_id)
        data = self.validate(req.maker, m, dict(req.payload))
        m.end_date = _date(data["end_date"], "End date")
        m.save(update_fields=["end_date", "updated_at"])
        self._audit("MEMBER_RETIRED", req, checker, m, {"end_date": data["end_date"]})
        return {"message": f"{_person_label(m.user)} retires on {data['end_date']}."}
