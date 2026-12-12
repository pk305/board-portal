"""A small GraphQL type that domain types expose as `pendingApproval` (MC-R2 "Awaiting approval").

    from apps.approvals.pending import PendingApproval, pending_approval_for

    @strawberry_django.field
    def pending_approval(self, root: Thing) -> PendingApproval | None:
        return pending_approval_for(root)

Kept free of other GraphQL type imports so any app can use it without import cycles.
"""
from datetime import datetime

import strawberry


@strawberry.type(description="A change to this record that is awaiting a checker (MC-R2).")
class PendingApproval:
    id: strawberry.ID
    action: str
    action_title: str
    rule: str
    submitted_at: datetime
    maker_name: str
    summary: str


def _to_type(req) -> PendingApproval:
    from . import registry

    action = registry.get(req.action)
    return PendingApproval(
        id=strawberry.ID(str(req.pk)), action=req.action, action_title=action.title, rule=req.rule,
        submitted_at=req.submitted_at, maker_name=req.maker.get_full_name() or req.maker.email,
        summary="; ".join(f"{label}: {new}" for label, _old, new in action.describe(req))[:255],
    )


def pending_approvals_for(target) -> list[PendingApproval]:
    from .services import pending_requests_for

    return [_to_type(r) for r in pending_requests_for(target)]


def pending_approval_for(target, code: str | None = None) -> PendingApproval | None:
    from .services import pending_request_for

    req = pending_request_for(target, code)
    return _to_type(req) if req else None
