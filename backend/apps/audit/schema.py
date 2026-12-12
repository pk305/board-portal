from datetime import datetime

import strawberry
import strawberry_django
from strawberry import auto
from strawberry.scalars import JSON
from strawberry.types import Info

from apps.core.permissions import HasRole, IsAuditReader, Role, get_user
from apps.core.types import PageInfo, paginate

from .models import AuditChainCheck, AuditLog
from .services import latest_chain_check, run_chain_check

# Re-running the full verification is O(records): system administrators and auditors only.
CanRecheckChain = HasRole(Role.SUPER_ADMIN, Role.AUDITOR)


@strawberry_django.type(AuditLog)
class AuditLogType:
    id: auto
    actor_email: auto
    action: auto
    object_type: auto
    object_id: auto
    object_repr: auto
    metadata: JSON
    ip_address: auto
    at: auto
    hash: auto


@strawberry.type
class AuditLogPage:
    items: list[AuditLogType]
    page_info: PageInfo


@strawberry.type
class AuditChainStatus:
    ok: bool
    first_broken_id: int | None
    checked_at: datetime
    records_checked: int
    scheduled: bool  # False when triggered by a person (recheckAuditChain)


def _status(check: AuditChainCheck) -> AuditChainStatus:
    return AuditChainStatus(ok=check.ok, first_broken_id=check.first_broken_id, checked_at=check.checked_at,
                            records_checked=check.records_checked, scheduled=check.triggered_by_id is None)


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuditReader])
    def audit_logs(
        self,
        info: Info,
        action: str | None = None,
        actor_email: str | None = None,
        object_type: str | None = None,
        object_id: str | None = None,
        since: datetime | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> AuditLogPage:
        qs = AuditLog.objects.all()
        if action:
            qs = qs.filter(action=action)
        if actor_email:
            qs = qs.filter(actor_email__icontains=actor_email)
        if object_type:
            qs = qs.filter(object_type=object_type)
        if object_id:
            qs = qs.filter(object_id=object_id.strip())
        if since:
            qs = qs.filter(at__gte=since)
        if date_from:
            qs = qs.filter(at__gte=date_from)
        if date_to:
            qs = qs.filter(at__lte=date_to)
        items, page = paginate(qs, offset, limit)
        return AuditLogPage(items=list(items), page_info=page)

    @strawberry.field(permission_classes=[IsAuditReader],
                      description="Result of the last full verification (nightly at 02:00, M10-R3, or recheckAuditChain).")
    def audit_chain_status(self, info: Info) -> AuditChainStatus:
        check = latest_chain_check() or run_chain_check()  # first ever call: verify once and store
        return _status(check)


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[CanRecheckChain],
                         description="Verify the whole audit chain now and store the result.")
    def recheck_audit_chain(self, info: Info) -> AuditChainStatus:
        return _status(run_chain_check(triggered_by=get_user(info)))
