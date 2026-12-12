from datetime import timedelta

from celery import shared_task
from django.utils import timezone

REMINDER_DAYS = (3, 1)


@shared_task
def send_evaluation_reminders(now=None) -> int:
    """M09 "completion tracking and reminders": daily, remind board members who have not yet
    completed an open evaluation 3 days and 1 day before it closes. The notice says only that
    an evaluation is waiting (S4), never its content."""
    from apps.entities.access import voting_members
    from apps.notifications.services import notify

    from .models import EvaluationCycle

    today = timezone.localdate(now or timezone.now())
    due_dates = {today + timedelta(days=d) for d in REMINDER_DAYS}
    sent = 0
    for cycle in EvaluationCycle.objects.filter(status=EvaluationCycle.Status.OPEN, closes_at__isnull=False).select_related("board"):
        if timezone.localdate(cycle.closes_at) not in due_dates:
            continue
        done = set(cycle.submissions.values_list("user_id", flat=True))
        for m in voting_members(cycle.board).select_related("user"):
            if m.user_id in done or not m.user.is_active:
                continue
            notify(m.user, "GENERAL", f"Reminder: please complete {cycle.title}",
                   f"Closes {timezone.localtime(cycle.closes_at):%d %B %Y}.", "/evaluations")
            done.add(m.user_id)
            sent += 1
    return sent
