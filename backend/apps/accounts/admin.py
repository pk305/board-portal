from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import LoginEvent, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["last_name"]
    list_display = ["email", "first_name", "last_name", "role", "director_type", "mfa_enabled", "is_active"]
    list_filter = ["role", "director_type", "mfa_enabled", "is_active"]
    search_fields = ["email", "first_name", "last_name"]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("first_name", "last_name", "title", "phone", "nationality", "timezone")}),
        ("Governance", {"fields": ("role", "director_type")}),
        ("Security", {"fields": ("mfa_enabled", "must_change_password", "failed_login_count", "locked_until", "token_version")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "first_name", "last_name", "role", "password1", "password2")}),)


@admin.register(LoginEvent)
class LoginEventAdmin(admin.ModelAdmin):
    list_display = ["at", "email_attempted", "outcome", "ip_address"]
    list_filter = ["outcome"]
    readonly_fields = [f.name for f in LoginEvent._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
