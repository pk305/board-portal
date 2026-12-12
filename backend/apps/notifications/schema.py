import strawberry
import strawberry_django
from django.utils import timezone
from strawberry import auto
from strawberry.types import Info

from apps.audit.services import log_event
from apps.core.permissions import IsAuthenticated, get_user

from .models import Notification
from .services import email_enabled, set_email_enabled


@strawberry_django.type(Notification)
class NotificationType:
    id: auto
    kind: auto
    title: auto
    body: auto
    link: auto
    created_at: auto
    read_at: auto


@strawberry.type
class NotificationPreferences:
    email_enabled: bool


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def notification_preferences(self, info: Info) -> NotificationPreferences:
        return NotificationPreferences(email_enabled=email_enabled(get_user(info)))

    @strawberry.field(permission_classes=[IsAuthenticated])
    def notifications(self, info: Info, unread_only: bool = False, limit: int = 30) -> list[NotificationType]:
        qs = Notification.objects.filter(user=get_user(info))
        if unread_only:
            qs = qs.filter(read_at__isnull=True)
        return list(qs[: min(limit, 100)])

    @strawberry.field(permission_classes=[IsAuthenticated])
    def unread_notification_count(self, info: Info) -> int:
        return Notification.objects.filter(user=get_user(info), read_at__isnull=True).count()


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAuthenticated],
                         description="Turn notification emails on or off; in-app notifications continue (M11-R3).")
    def set_email_notifications(self, info: Info, enabled: bool) -> NotificationPreferences:
        user = get_user(info)
        set_email_enabled(user, enabled)
        log_event("NOTIFICATION_PREFERENCES_UPDATED", actor=user, obj=user, metadata={"email_enabled": enabled})
        return NotificationPreferences(email_enabled=enabled)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def mark_notifications_read(self, info: Info, ids: list[strawberry.ID] | None = None) -> int:
        qs = Notification.objects.filter(user=get_user(info), read_at__isnull=True)
        if ids:
            qs = qs.filter(pk__in=ids)
        return qs.update(read_at=timezone.now())
