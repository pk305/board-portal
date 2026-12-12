from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from apps.core.views import PortalGraphQLView, health, ready
from apps.meetings.views import meeting_ics

from .schema import schema


urlpatterns = [
    path("graphql/", csrf_exempt(PortalGraphQLView.as_view(schema=schema))),
    path("api/meetings/<uuid:meeting_id>/calendar.ics", meeting_ics, name="meeting-ics"),
    path("health/", health, name="health"),
    path("ready/", ready, name="ready"),
]
