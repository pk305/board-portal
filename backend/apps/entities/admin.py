from django.contrib import admin

from .models import Board, BoardMembership, Entity


class MembershipInline(admin.TabularInline):
    model = BoardMembership
    extra = 0
    autocomplete_fields = ["user"]


@admin.register(Entity)
class EntityAdmin(admin.ModelAdmin):
    list_display = ["name", "entity_type", "country", "regulator", "licence_number", "licence_expiry", "is_active"]
    list_filter = ["entity_type", "country", "is_active"]
    search_fields = ["name", "registration_number"]


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    list_display = ["name", "entity", "kind", "quorum_percent", "is_active"]
    list_filter = ["kind", "entity"]
    inlines = [MembershipInline]
