"""iCalendar (RFC 5545) export so directors can add meetings to Outlook/Google."""
from django.http import Http404, HttpResponse
from django.utils import timezone

from apps.core.errors import PermissionDenied
from apps.entities.access import assert_board_access

from .models import Meeting


def _fmt(dt):
    return timezone.localtime(dt, timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def meeting_ics(request, meeting_id):
    if not request.user.is_authenticated:
        return HttpResponse(status=401)
    try:
        m = Meeting.objects.get(pk=meeting_id)
        assert_board_access(request.user, m.board_id)
    except (Meeting.DoesNotExist, PermissionDenied) as exc:
        raise Http404 from exc
    # Only title/time/location - never paper contents - leave the portal.
    body = "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Board Portal//EN", "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{m.id}@board-portal",
        f"DTSTAMP:{_fmt(timezone.now())}",
        f"DTSTART:{_fmt(m.starts_at)}",
        f"DTEND:{_fmt(m.ends_at)}",
        f"SUMMARY:{_esc(m.title)}",
        f"LOCATION:{_esc(m.location or m.virtual_link)}",
        "CLASS:CONFIDENTIAL",
        "END:VEVENT", "END:VCALENDAR", "",
    ])
    resp = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="meeting-{m.id}.ics"'
    return resp
