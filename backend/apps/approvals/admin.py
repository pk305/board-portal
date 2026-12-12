from django.contrib import admin

from .models import ApprovalRequest


@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    """Read-only: decisions are made in the portal so the rules are enforced (MC-R1)."""

    list_display = ["submitted_at", "action", "target_label", "status", "maker", "checker", "escalated_at"]
    list_filter = ["status", "action"]
    readonly_fields = [f.name for f in ApprovalRequest._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
