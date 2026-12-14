"""Root GraphQL schema: merges every domain app's Query and Mutation."""
import strawberry
from django.conf import settings
from strawberry.extensions import (
    DisableIntrospection,
    MaskErrors,
    MaxAliasesLimiter,
    MaxTokensLimiter,
    QueryDepthLimiter,
)
from strawberry.tools import merge_types
from strawberry_django.optimizer import DjangoOptimizerExtension

from apps.accounts.schema import Mutation as AccountsMutation
from apps.accounts.schema import Query as AccountsQuery
from apps.approvals.schema import ApprovalsMutation, ApprovalsQuery
from apps.audit.extensions import AuditMutationsExtension
from apps.audit.schema import Mutation as AuditMutation
from apps.audit.schema import Query as AuditQuery
from apps.compliance.schema import Mutation as ComplianceMutation
from apps.compliance.schema import Query as ComplianceQuery
from apps.core.errors import PortalError
from apps.core.request_cache import ReadOnlyRequestCache
from apps.core.schema import Mutation as CoreMutation
from apps.core.schema import Query as CoreQuery
from apps.dashboard import Query as DashboardQuery
from apps.documents.schema import Mutation as DocumentsMutation
from apps.documents.schema import Query as DocumentsQuery
from apps.entities.schema import Mutation as EntitiesMutation
from apps.entities.schema import Query as EntitiesQuery
from apps.evaluations.schema import Mutation as EvaluationsMutation
from apps.evaluations.schema import Query as EvaluationsQuery
from apps.meetings.schema import Mutation as MeetingsMutation
from apps.meetings.schema import Query as MeetingsQuery
from apps.notifications.schema import Mutation as NotificationsMutation
from apps.notifications.schema import Query as NotificationsQuery
from apps.resolutions.schema import Mutation as ResolutionsMutation
from apps.resolutions.schema import Query as ResolutionsQuery
from apps.risk.schema import Mutation as RiskMutation
from apps.risk.schema import Query as RiskQuery

Query = merge_types(
    "Query",
    (
        AccountsQuery, EntitiesQuery, MeetingsQuery, DocumentsQuery, ResolutionsQuery,
        ComplianceQuery, RiskQuery, EvaluationsQuery, AuditQuery, NotificationsQuery,
        DashboardQuery, CoreQuery, ApprovalsQuery,
    ),
)
Mutation = merge_types(
    "Mutation",
    (
        AccountsMutation, EntitiesMutation, MeetingsMutation, DocumentsMutation,
        ResolutionsMutation, ComplianceMutation, RiskMutation, EvaluationsMutation,
        NotificationsMutation, CoreMutation, AuditMutation, ApprovalsMutation,
    ),
)


def _should_mask(error) -> bool:
    # Show our own business errors; hide internals (A.8.15 / OWASP info leakage)
    return not isinstance(getattr(error, "original_error", None), PortalError)


extensions = [
    DjangoOptimizerExtension,
    QueryDepthLimiter(max_depth=settings.GRAPHQL_MAX_DEPTH),
    MaxTokensLimiter(max_token_count=settings.GRAPHQL_MAX_TOKENS),
    MaxAliasesLimiter(max_alias_count=15),
    AuditMutationsExtension,
    ReadOnlyRequestCache,  # per-request permission memo for queries (no N+1 on lists)
]
if not settings.DEBUG:
    extensions.append(MaskErrors(should_mask_error=_should_mask))
if not settings.GRAPHQL_INTROSPECTION:
    extensions.append(DisableIntrospection)

schema = strawberry.Schema(query=Query, mutation=Mutation, extensions=extensions)
