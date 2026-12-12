from datetime import timedelta

from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.core.permissions import Role


@shared_task(autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def send_notification_email(notification_id: str):
    from .models import Notification
    from .services import deliver_email

    deliver_email(Notification.objects.select_related("user").get(pk=notification_id))


@shared_task
def send_meeting_reminders():
    """Reminders 7 days and 24 hours before each meeting to members who haven't RSVP'd / accepted."""
    from apps.meetings.models import Meeting

    from .services import notify

    now = timezone.now()
    for hours in (24 * 7, 24):
        window_start, window_end = now + timedelta(hours=hours), now + timedelta(hours=hours + 1)
        for m in Meeting.objects.filter(starts_at__range=(window_start, window_end)).exclude(status="CANCELLED"):
            for att in m.attendance.select_related("user").exclude(rsvp="DECLINED"):
                notify(att.user, "MEETING", f"Reminder: {m.title}",
                       f"Starts {timezone.localtime(m.starts_at):%A %d %B %Y, %H:%M}.", f"/meetings/{m.id}")


@shared_task
def flag_overdue_action_items():
    from apps.meetings.models import ActionItem

    from .services import notify

    overdue = ActionItem.objects.filter(due_date__lt=timezone.localdate(), status__in=["OPEN", "IN_PROGRESS"])
    for item in overdue.select_related("owner"):
        item.status = ActionItem.Status.OVERDUE
        item.save(update_fields=["status"])
        if item.owner_id and item.owner.is_active:  # owner may be optional/removed
            notify(item.owner, "ACTION_ITEM", f"Overdue action: {item.title}", f"Was due {item.due_date:%d %B %Y}.", "/actions")


@shared_task
def compliance_due_alerts():
    """Daily 07:00 (beat "compliance-due"): overdue flag + owner alert once, 14/7/1-day reminders.

    The rules live in apps.compliance.services.flag_overdue_and_remind (M08-R1 / W7).
    """
    from apps.compliance.services import flag_overdue_and_remind

    return flag_overdue_and_remind()


@shared_task
def licence_expiry_alerts():
    from apps.entities.models import Entity

    from .services import notify

    soon = timezone.localdate() + timedelta(days=90)
    expiring = Entity.objects.filter(is_active=True, licence_expiry__lte=soon)
    if not expiring.exists():
        return 0
    names = ", ".join(f"{e} ({e.licence_expiry:%d %b %Y})" for e in expiring)
    for u in get_user_model().objects.filter(role__in=[Role.COMPANY_SECRETARY, Role.SUPER_ADMIN], is_active=True):
        notify(u, "COMPLIANCE", "Licences expiring within 90 days", names, "/entities")
    return expiring.count()
