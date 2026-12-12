"""In-app + email notifications.

Emails NEVER contain paper content - only a prompt to sign in to the portal
(ISO/IEC 27001 A.5.14 information transfer).
"""
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q
from django.utils import timezone

from .models import Notification

# S4 / M11-R1: email subjects and bodies never carry board content (meeting or
# resolution titles, outcomes, names). The in-app title is unchanged.
EMAIL_SUBJECTS = {
    Notification.Kind.MEETING: "Board Portal: you have a new notification about a meeting",
    Notification.Kind.BOARD_PACK: "Board Portal: a board pack is available",
    Notification.Kind.MINUTES: "Board Portal: you have a new notification about minutes",
    Notification.Kind.VOTE: "Board Portal: you have a new notification about a resolution",
    Notification.Kind.ACTION_ITEM: "Board Portal: you have a new notification about an action item",
    Notification.Kind.COMPLIANCE: "Board Portal: you have a new compliance notification",
    Notification.Kind.RECORDS: "Board Portal: you have a new notification about records",
    Notification.Kind.SECURITY: "Board Portal: security notification",
    Notification.Kind.APPROVAL: "Board Portal: you have a new notification about an approval",
    Notification.Kind.GENERAL: "Board Portal: you have a new notification",
}


def notify(user, kind: str, title: str, body: str = "", link: str = "", email: bool = True) -> Notification:
    n = Notification.objects.create(user=user, kind=kind, title=title, body=body, link=link)
    if email and email_enabled(user):  # M11-R3: in-app is always kept
        from django.db import transaction

        from .tasks import send_notification_email

        def _dispatch():
            try:
                send_notification_email.delay(str(n.id))
            except Exception:  # noqa: BLE001 - broker down shouldn't break the request
                pass

        transaction.on_commit(_dispatch)
    return n


def notify_board(board, kind: str, title: str, body: str = "", link: str = ""):
    from apps.entities.access import voting_members
    from apps.entities.models import BoardMembership

    today = timezone.localdate()
    users = {m.user for m in voting_members(board).select_related("user")}
    # M11-R2: the board's *current* secretary (seat started, not ended) - same rule as entities.access.
    secretaries = BoardMembership.objects.filter(board=board, position="SECRETARY", start_date__lte=today).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today)
    ).select_related("user")
    users |= {m.user for m in secretaries}
    for u in users:
        if u.is_active:
            notify(u, kind, title, body, link)


def render_email(n: Notification) -> tuple[str, str]:
    """Generic subject per kind and a sign-in prompt; never the notification title or body (S4)."""
    url = f"{settings.FRONTEND_URL}{n.link or '/'}"
    subject = EMAIL_SUBJECTS.get(n.kind, EMAIL_SUBJECTS[Notification.Kind.GENERAL])
    return subject, (
        f"Dear {n.user.first_name or 'Director'},\n\n"
        "You have a new notification in the Board Portal.\n\n"
        f"Please sign in to the Board Portal to view the details:\n{url}\n\n"
        "This message intentionally contains no confidential content.\n"
    )


def email_enabled(user) -> bool:
    from .models import NotificationPreference

    prefs = NotificationPreference.objects.filter(user=user).first()
    return prefs.email_enabled if prefs else True


def set_email_enabled(user, enabled: bool):
    from .models import NotificationPreference

    NotificationPreference.objects.update_or_create(user=user, defaults={"email_enabled": enabled})


def deliver_email(n: Notification):
    subject, body = render_email(n)
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [n.user.email], fail_silently=False)
    Notification.objects.filter(pk=n.pk).update(emailed=True)
