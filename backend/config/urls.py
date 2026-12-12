from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from apps.core.views import PortalGraphQLView, health, ready
from apps.meetings.views import meeting_ics

from .schema import schema


urlpatterns = [
    # JWT bearer auth is used for GraphQL, so CSRF is not applicable here.
    path("graphql/", csrf_exempt(PortalGraphQLView.as_view(schema=schema))),
    path("api/meetings/<uuid:meeting_id>/calendar.ics", meeting_ics, name="meeting-ics"),
    # Liveness (no dependencies) and readiness (database, Redis, storage).
    path("health/", health, name="health"),
    path("ready/", ready, name="ready"),
]
