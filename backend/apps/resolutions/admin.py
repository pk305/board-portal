from django.contrib import admin

from .models import Resolution, Vote


class VoteInline(admin.TabularInline):
    model = Vote
    extra = 0
    readonly_fields = ["voter", "choice", "cast_at", "receipt_hash"]
    can_delete = False


@admin.register(Resolution)
class ResolutionAdmin(admin.ModelAdmin):
    list_display = ["reference", "title", "board", "category", "resolution_type", "method", "status"]
    list_filter = ["status", "method", "category", "board"]
    search_fields = ["reference", "title"]
    inlines = [VoteInline]
