from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.core.permissions import Role

from .models import Document


@shared_task
def flag_records_due_for_disposal():
    """ISO 15489: list records past retention (never auto-delete; disposal needs approval)."""
    from apps.notifications.services import notify

    due = Document.objects.alive().filter(retention_until__lt=timezone.localdate(), legal_hold=False,
                                          disposal_approved_at__isnull=True)
    count = due.count()
    if count:
        for sec in get_user_model().objects.filter(role=Role.COMPANY_SECRETARY, is_active=True):
            notify(sec, "RECORDS", "Records due for disposal review",
                   f"{count} document(s) have passed their retention period.", "/documents?retention=due")
    return count
