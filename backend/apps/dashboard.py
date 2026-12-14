"""Director home dashboard - one round-trip for the landing page."""
import strawberry
from django.db.models import Exists, OuterRef
from django.utils import timezone
from strawberry.types import Info

from apps.core.permissions import IsAuthenticated, get_user
from apps.entities.access import visible_board_ids


@strawberry.type
class DashboardStats:
    upcoming_meetings: int
    pending_votes: int
    open_action_items: int
    overdue_action_items: int
    unread_papers: int
    pending_attestations: int
    unread_notifications: int


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def dashboard_stats(self, info: Info) -> DashboardStats:
        from apps.compliance.models import Policy
        from apps.documents.access import visible_documents
        from apps.meetings.models import ActionItem, Meeting
        from apps.notifications.models import Notification
        from apps.resolutions.models import Resolution
        from apps.compliance.models import PolicyAttestation
        from apps.resolutions.services import filter_eligible

        user = get_user(info)
        boards = visible_board_ids(user)
        open_res = Resolution.objects.filter(status="OPEN", board_id__in=boards).exclude(votes__voter=user)
        actions = ActionItem.objects.filter(owner=user)
        papers = visible_documents(user).filter(meeting__ends_at__gte=timezone.now()).exclude(access_logs__user=user)
        policies = Policy.objects.filter(status="APPROVED", requires_attestation=True)
        return DashboardStats(
            upcoming_meetings=Meeting.objects.filter(board_id__in=boards, ends_at__gte=timezone.now())
            .exclude(status__in=["DRAFT", "CANCELLED"]).count(),
            pending_votes=len(filter_eligible(open_res, user)),
            open_action_items=actions.filter(status__in=["OPEN", "IN_PROGRESS"]).count(),
            overdue_action_items=actions.filter(status="OVERDUE").count(),
            unread_papers=papers.count(),
            pending_attestations=policies.exclude(
                Exists(PolicyAttestation.objects.filter(policy=OuterRef("pk"), user=user, policy_version=OuterRef("version")))
            ).count(),
            unread_notifications=Notification.objects.filter(user=user, read_at__isnull=True).count(),
        )
