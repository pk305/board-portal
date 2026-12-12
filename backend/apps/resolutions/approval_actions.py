"""MC9 maker-checker actions: open voting on a resolution, or withdraw it (doc 02 M06-R10, W5 step 2).

Maker: the person who drafted the resolution (a chair or secretary of the board).
Checker: the chair or another person who manages the board (chair or secretary seat),
never the drafter. With nobody else managing the board the engine routes it to the
Group Company Secretary, or the Group CEO when the GCS is the maker (MC-R7).

A chair or secretary who did NOT draft the resolution still opens or withdraws it
directly (services.open_voting / services.withdraw): the rule is about the drafter, and
a different manager acting is already a second pair of eyes on the drafter's text.

The same rules as a direct opening apply when the checker approves: status, D3
switches, eligible voters, closing time and WD3 limit. Who may vote is fixed at that
moment (M06-R1, W5 step 4), not at submission.
"""
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.approvals.registry import ApprovalAction, register
from apps.core.errors import ValidationFailed
from apps.entities.access import MANAGING_SEATS, can_manage_board
from apps.entities.models import BoardMembership

from . import services
from .models import Resolution

OPEN_VOTING = "MC9_OPEN_VOTING"
WITHDRAW = "MC9_WITHDRAW"


def board_managers(board_id):
    today = timezone.localdate()
    seats = BoardMembership.objects.filter(board_id=board_id, position__in=MANAGING_SEATS, start_date__lte=today).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today))
    return get_user_model().objects.filter(pk__in=seats.values("user_id"), is_active=True)


def _dt(value):
    if not value:
        return None
    parsed = parse_datetime(str(value))
    if parsed is None:
        raise ValidationFailed("The closing time is not a valid date and time.")
    return parsed if timezone.is_aware(parsed) else timezone.make_aware(parsed)


class _MC9(ApprovalAction):
    rule = "MC9"
    model = Resolution

    def can_submit(self, user, target) -> bool:
        return target is not None and can_manage_board(user, target.board_id)

    def board_for(self, target, payload):
        return target.board

    def target_label(self, target, payload):
        return f"{target.reference} {target.title}"

    def snapshot(self, target) -> dict:
        return {"status": target.status, "title": target.title, "body": target.body, "method": target.method,
                "resolution_type": target.resolution_type, "secret_ballot": target.secret_ballot,
                "agenda_item_id": target.agenda_item_id}

    def eligible_checkers(self, req):
        return board_managers(req.board_id)

    def conflicted_user_ids(self, req) -> set:
        target = req.target
        return {target.created_by_id} - {None} if target is not None else set()

    def _common_rows(self, req, new_status):
        r = req.target
        return [
            ("Resolution", None, f"{r.reference} {r.title}" if r else req.target_label),
            ("Status", "Draft" if req.before.get("status") == "DRAFT" else req.before.get("status"), new_status),
        ]


@register
class OpenVoting(_MC9):
    code = OPEN_VOTING
    title = "Open voting on a resolution"
    effect_note = ("On approval voting opens and the eligible members are asked to vote. Who may vote is fixed "
                   "at that moment: current voting members, less anyone recused from the linked agenda item.")

    def validate(self, maker, target, payload):
        if reason := services.open_state_error(target):
            raise ValidationFailed(reason)
        closes_at = _dt(payload.get("closes_at"))
        if closes_at is not None and closes_at <= timezone.now():
            raise ValidationFailed("The closing time must be in the future.")
        return {"closes_at": closes_at.isoformat() if closes_at else None}

    def describe(self, req):
        r = req.target
        rows = self._common_rows(req, "Open")
        if r is not None:
            rows += [
                ("Wording", None, r.body),
                ("Type", None, Resolution.ResolutionType(r.resolution_type).label),
                ("Method", None, Resolution.Method(r.method).label),
                ("Secret ballot", None, "Yes" if r.secret_ballot else "No"),
                ("Eligible voters now", None, str(services.eligible_users(r).count())),
            ]
        closes = _dt(req.payload.get("closes_at"))
        rows.append(("Voting closes", None, f"{timezone.localtime(closes):%d %B %Y, %H:%M}" if closes
                     else ("The circular limit (decision WD3)" if r is not None and r.method == Resolution.Method.CIRCULAR
                           else "When the chair or secretary closes it")))
        return rows

    def apply(self, req, checker):
        r = Resolution.objects.select_for_update(of=("self",)).select_related("board").get(pk=req.object_id)
        services.apply_open(r, checker, _dt(req.payload.get("closes_at")), audit={
            "maker": req.maker.email, "approval_request": str(req.pk), "rule": "MC9"})
        return {"message": f"Voting opened; {r.eligible_voters.count()} eligible members were asked to vote."}


@register
class WithdrawResolution(_MC9):
    code = WITHDRAW
    title = "Withdraw a resolution"
    effect_note = "On approval the resolution is withdrawn with the maker's reason as the outcome note."

    def validate(self, maker, target, payload):
        if reason := services.withdraw_state_error(target):
            raise ValidationFailed(reason)
        return {}

    def describe(self, req):
        return self._common_rows(req, "Withdrawn") + [("Outcome note", None, req.reason)]

    def apply(self, req, checker):
        r = Resolution.objects.select_for_update().get(pk=req.object_id)
        services.apply_withdraw(r, checker, req.reason, audit={
            "maker": req.maker.email, "approval_request": str(req.pk), "rule": "MC9"})
        return {"message": "Resolution withdrawn."}
