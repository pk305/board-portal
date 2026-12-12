"""Minutes waiting on the chair, as a native inbox source (W6, MC5; MC-R8 escalation).

- CIRCULATED minutes of a concluded meeting wait for a chair who did not write them
  (kind "MC5"). When no such chair exists the secretary routes them through the
  MC5_APPROVE_MINUTES request instead, which the engine lists itself, so they are
  left out here once that request is pending.
- CHAIR_REVIEW minutes wait for the chair's review (kind "MINUTES_REVIEW").

`minutes_inbox(None)` returns every waiting item, for the escalation job. The wait is
measured from the last change to the minutes (they cannot be edited outside draft, so
that is when they entered their current status).
"""
from apps.approvals.registry import InboxItem
from apps.approvals.services import pending_request_for
from apps.entities.access import current_memberships
from apps.entities.models import BoardMembership

from .approval_actions import APPROVE_MINUTES
from .models import Meeting, Minutes
from .services import minutes_drafter_ids


def minutes_inbox(user):
    qs = (Minutes.objects.filter(status__in=[Minutes.Status.CIRCULATED, Minutes.Status.CHAIR_REVIEW])
          .exclude(meeting__status=Meeting.Status.CANCELLED)
          .select_related("meeting", "meeting__board", "drafted_by"))
    if user is not None:
        chaired = current_memberships(user).filter(position=BoardMembership.Position.CHAIR).values("board_id")
        qs = qs.filter(meeting__board_id__in=chaired)
    items = []
    for minutes in qs:
        meeting = minutes.meeting
        if minutes.status == Minutes.Status.CIRCULATED:
            if meeting.status != Meeting.Status.CONCLUDED:
                continue  # not approvable yet (the meeting has not closed)
            if pending_request_for(minutes, APPROVE_MINUTES) is not None:
                continue  # escalated through the engine; listed there
            drafters = minutes_drafter_ids(minutes)
            if user is not None and user.pk in drafters:
                continue  # MC5: the writer cannot approve
            kind, title = "MC5", f"Approve minutes: {meeting.title}"
        else:
            kind, title = "MINUTES_REVIEW", f"Review draft minutes: {meeting.title}"
        items.append(InboxItem(
            key=f"minutes:{minutes.pk}:{minutes.status}:v{minutes.version}", kind=kind, title=title,
            link=f"/meetings/{meeting.pk}", waiting_since=minutes.updated_at, board=meeting.board,
            maker=minutes.drafted_by, extra={"meeting_id": str(meeting.pk)},
        ))
    return items
