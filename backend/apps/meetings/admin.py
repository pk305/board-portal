from django.contrib import admin

from .models import ActionItem, AgendaItem, Attendance, Meeting, Minutes


class AgendaInline(admin.TabularInline):
    model = AgendaItem
    extra = 0
    fields = ["order", "number", "title", "item_type", "presenter", "duration_minutes"]


class AttendanceInline(admin.TabularInline):
    model = Attendance
    extra = 0


@admin.register(Meeting)
class MeetingAdmin(admin.ModelAdmin):
    list_display = ["title", "board", "meeting_type", "status", "starts_at", "quorum_confirmed"]
    list_filter = ["status", "meeting_type", "board"]
    date_hierarchy = "starts_at"
    inlines = [AgendaInline, AttendanceInline]


admin.site.register(Minutes)
admin.site.register(ActionItem)
