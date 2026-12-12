"""Maker-checker actions for meetings (doc 02 "Maker-checker rules", W3, W6).

MC8_PUBLISH_PACK (M04-R11, W3)
    Maker: the board's secretary (anyone with the chair or secretary seat may submit).
    Checker: a current chair of that board, who approves the agenda and the pack.
    The papers are attached as supporting documents and the agenda is listed for the
    checker. If the chair is the maker, or the board has no chair, the engine routes it
    to the Group Company Secretary (Group CEO when the GCS is the maker), MC-R7.
    The notice-period policy (WD2) is applied at submission and again at approval;
    publication, notices and audit happen on approval.

MC5_APPROVE_MINUTES (M05-R6, MC-R7)
    Normally the chair approves circulated minutes directly (setMinutesStatus). This
    action is used only when no current chair may approve: the chair drafted or edited
    them, or there is no chair. Everyone who wrote the minutes is conflicted, so the
    engine routes the approval to the Group Company Secretary, or the Group CEO when the
    GCS wrote them. A newly seated chair who did not write them may also approve.
"""
import hashlib

from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.approvals.registry import ApprovalAction, register
from apps.core.errors import ValidationFailed
from apps.entities.access import can_manage_board

from . import services
from .models import Meeting, Minutes

PUBLISH_PACK = "MC8_PUBLISH_PACK"
APPROVE_MINUTES = "MC5_APPROVE_MINUTES"


def _chairs(board_id):
    return get_user_model().objects.filter(pk__in=[u.pk for u in services.board_chair_users(board_id)])


def _when(meeting: Meeting) -> str:
    return f"{timezone.localtime(meeting.starts_at):%d %B %Y, %H:%M}"


@register
class PublishPack(ApprovalAction):
    code = PUBLISH_PACK
    rule = "MC8"
    title = "Publish a board pack"
    model = Meeting
    effect_note = ("On approval the agenda and papers are released to the board's members, who are notified "
                   "without any paper content. If the agenda or papers change before then, the secretary "
                   "must submit the pack again.")

    def can_submit(self, user, target) -> bool:
        return target is not None and can_manage_board(user, target.board_id)

    def board_for(self, target, payload):
        return target.board

    def target_label(self, target, payload):
        return f"{target.title} ({timezone.localtime(target.starts_at):%d %b %Y})"

    def validate(self, maker, target, payload):
        late_reason = (payload.get("late_reason") or "").strip()
        if error := services.pack_publication_error(target, late_reason):
            raise ValidationFailed(error)
        late = services.pack_publication_is_late(target)
        return {"late_reason": late_reason if late else "", "late_at_submission": late}

    def snapshot(self, target) -> dict:
        # What the chair approves: if any of this changes, the approval no longer matches (MC-R5).
        agenda = list(target.agenda_items.order_by("order", "number", "id").values_list(
            "id", "parent_id", "number", "title", "item_type", "is_confidential"))
        papers = list(services.meeting_papers(target).order_by("id").values_list(
            "id", "title", "current_version_id", "agenda_item_id"))
        return {"status": target.status, "starts_at": target.starts_at, "agenda": agenda, "papers": papers}

    def eligible_checkers(self, req):
        return _chairs(req.board_id)

    def describe(self, req):
        meeting = req.target
        before = req.before or {}
        papers = before.get("papers", [])
        per_item: dict = {}
        for _id, _title, _ver, item_id in papers:
            per_item[item_id] = per_item.get(item_id, 0) + 1
        rows = [
            ("Meeting", None, f"{meeting.title}, {_when(meeting)}" if meeting else req.target_label),
            ("Status", Meeting.Status.SCHEDULED.label, Meeting.Status.PACK_PUBLISHED.label),
        ]
        for i, (item_id, parent_id, number, title, item_type, confidential) in enumerate(before.get("agenda", []), 1):
            count = per_item.get(item_id, 0)
            bits = [AgendaItemLabel.get(item_type, item_type)]
            if confidential:
                bits.append("confidential")
            bits.append(f"{count} paper{'s' if count != 1 else ''}")
            indent = "    " if parent_id else ""
            rows.append((f"Agenda item {i}", None, f"{indent}{number + ' ' if number else ''}{title} ({', '.join(bits)})"))
        rows.append(("Papers", None, f"{len(papers)} attached below" if papers else "None"))
        late = req.payload.get("late_reason")
        rows.append(("Late publication", None, f"Yes: {late}" if late else "No, within the notice period"))
        return rows

    def apply(self, req, checker):
        meeting = Meeting.objects.select_for_update().select_related("board").get(pk=req.object_id)
        services.publish_pack(meeting, checker, req.payload.get("late_reason", ""), audit={
            "maker": req.maker.email, "approved_by": checker.email, "approval_request": str(req.pk), "rule": "MC8"})
        return {"message": "Board pack published; members have been notified."}


AgendaItemLabel = {
    "PROCEDURAL": "Procedural", "DECISION": "For decision", "DISCUSSION": "For discussion",
    "NOTING": "For noting", "INFORMATION": "For information",
}


@register
class ApproveMinutes(ApprovalAction):
    code = APPROVE_MINUTES
    rule = "MC5"
    title = "Approve minutes (no eligible chair)"
    model = Minutes
    effect_note = ("The board's chair drafted or edited these minutes (or the board has no chair), so the approval "
                   "goes to the Group Company Secretary. On approval the minutes are locked with a fingerprint "
                   "and the meeting becomes \"Minutes approved\".")

    def can_submit(self, user, target) -> bool:
        return target is not None and can_manage_board(user, target.meeting.board_id)

    def board_for(self, target, payload):
        return target.meeting.board

    def target_label(self, target, payload):
        return f"Minutes of {target.meeting.title} (v{target.version})"

    def validate(self, maker, target, payload):
        if target.status != Minutes.Status.CIRCULATED:
            raise ValidationFailed("Only circulated minutes can be approved.")
        if target.meeting.status != Meeting.Status.CONCLUDED:
            raise ValidationFailed("The meeting must be concluded before its minutes are approved.")
        if services.minutes_chair_approvers(target):
            raise ValidationFailed("The chair of the board can approve these minutes directly.")
        return {}

    def snapshot(self, target) -> dict:
        return {"status": target.status, "version": target.version,
                "sha256": hashlib.sha256(target.content.encode()).hexdigest(), "meeting_status": target.meeting.status}

    def conflicted_user_ids(self, req) -> set:
        target = req.target
        return services.minutes_drafter_ids(target) if target is not None else set()

    def eligible_checkers(self, req):
        return _chairs(req.board_id)

    def describe(self, req):
        target = req.target
        drafters = get_user_model().objects.filter(pk__in=self.conflicted_user_ids(req))
        return [
            ("Meeting", None, f"{target.meeting.title}, {_when(target.meeting)}" if target else req.target_label),
            ("Minutes version", None, str(req.before.get("version"))),
            ("Status", Minutes.Status.CIRCULATED.label, Minutes.Status.APPROVED.label),
            ("Written by", None, ", ".join(sorted(u.get_full_name() or u.email for u in drafters))),
            ("Text fingerprint (SHA-256)", None, req.before.get("sha256")),
        ]

    def apply(self, req, checker):
        minutes = Minutes.objects.select_for_update().select_related("meeting", "meeting__board").get(pk=req.object_id)
        if minutes.status != Minutes.Status.CIRCULATED or minutes.meeting.status != Meeting.Status.CONCLUDED:
            raise ValidationFailed("The minutes are no longer circulated for approval.")
        services.approve_minutes(minutes, checker, audit={
            "maker": req.maker.email, "approval_request": str(req.pk), "rule": "MC5", "escalated": True})
        return {"message": "Minutes approved and locked."}
