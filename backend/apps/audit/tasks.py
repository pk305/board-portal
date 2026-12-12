import logging

from celery import shared_task
from django.contrib.auth import get_user_model

from apps.core.permissions import Role

from .services import run_chain_check

logger = logging.getLogger(__name__)


@shared_task
def verify_audit_chain():
    """Nightly full verification (M10-R3); the stored result is what auditChainStatus returns."""
    check = run_chain_check()
    ok, broken = check.ok, check.first_broken_id
    if not ok:
        logger.critical("AUDIT CHAIN BROKEN at id=%s", broken)
        from apps.notifications.services import notify

        for admin in get_user_model().objects.filter(role__in=[Role.SUPER_ADMIN, Role.AUDITOR], is_active=True):
            notify(admin, "SECURITY", "Audit trail integrity alert",
                   f"The audit log hash chain is broken at record {broken}. Investigate immediately.", "/audit")
    return ok
