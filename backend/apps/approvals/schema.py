import strawberry
from strawberry.types import Info

from apps.core.permissions import IsAuthenticated, get_user

from . import services
from .models import ApprovalRequest
from .types import ApprovalDecisionResult, ApprovalInboxItem, ApprovalRequestType, inbox_item, to_type


@strawberry.type
class ApprovalsQuery:
    @strawberry.field(permission_classes=[IsAuthenticated],
                      description="Items waiting for the viewer's decision: approval requests and native workflows.")
    def approval_inbox(self, info: Info) -> list[ApprovalInboxItem]:
        return [inbox_item(i) for i in services.inbox_for(get_user(info))]

    @strawberry.field(permission_classes=[IsAuthenticated], description="Number of items in approvalInbox (nav badge).")
    def approval_inbox_count(self, info: Info) -> int:
        return len(services.inbox_for(get_user(info)))

    @strawberry.field(permission_classes=[IsAuthenticated], description="Requests the viewer submitted (as maker).")
    def my_approval_requests(self, info: Info, status: str | None = None, limit: int = 100) -> list[ApprovalRequestType]:
        qs = ApprovalRequest.objects.filter(maker=get_user(info)).select_related("maker", "checker", "board")
        if status:
            qs = qs.filter(status=status)
        return [to_type(r) for r in qs[: max(1, min(limit, 500))]]

    @strawberry.field(permission_classes=[IsAuthenticated])
    def approval_request(self, info: Info, id: strawberry.ID) -> ApprovalRequestType:
        return to_type(services.get_request_for(get_user(info), id))


@strawberry.type
class ApprovalsMutation:
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def approve_request(self, info: Info, id: strawberry.ID, comment: str = "") -> ApprovalDecisionResult:
        req, result = services.approve(get_user(info), id, comment)
        message = result.get("message")
        if req.status != ApprovalRequest.Status.APPROVED:
            message = req.decision_reason
        return ApprovalDecisionResult(request=to_type(req), message=message,
                                      one_time_password=result.get("one_time_password"))

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def reject_request(self, info: Info, id: strawberry.ID, reason: str) -> ApprovalRequestType:
        return to_type(services.reject(get_user(info), id, reason))

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def withdraw_request(self, info: Info, id: strawberry.ID, reason: str = "") -> ApprovalRequestType:
        return to_type(services.withdraw(get_user(info), id, reason))

    @strawberry.mutation(permission_classes=[IsAuthenticated],
                         description="Maker submits a new version; approval starts again (MC-R5).")
    def resubmit_request(self, info: Info, id: strawberry.ID, reason: str | None = None) -> ApprovalRequestType:
        return to_type(services.resubmit(get_user(info), id, reason=reason))
