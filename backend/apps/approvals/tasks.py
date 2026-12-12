from celery import shared_task


@shared_task
def escalate_overdue_approvals() -> int:
    """MC-R8: flag items waiting longer than SystemSettings.checker_escalation_working_days (D4)."""
    from .services import escalate_overdue

    return escalate_overdue()
