from django.contrib import admin

from .models import CapitalPosition, KeyRiskIndicator, KriReading, ReinsurancePlacement, Risk


class KriInline(admin.TabularInline):
    model = KeyRiskIndicator
    extra = 0


@admin.register(Risk)
class RiskAdmin(admin.ModelAdmin):
    list_display = ["code", "title", "entity", "category", "residual_likelihood", "residual_impact", "status", "owner"]
    list_filter = ["category", "status", "entity"]
    inlines = [KriInline]


@admin.register(ReinsurancePlacement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = ["name", "client", "entity", "placement_type", "line_of_business", "inception_date", "expiry_date", "status"]
    list_filter = ["placement_type", "status", "entity"]
    # MC14 is applied through the portal only (proposal, then the company secretary's check).
    readonly_fields = ["status", "approving_resolution", "approval_proposed_by", "approval_proposed_at", "board_approved_by",
                       "board_approved_at", "approval_rejected_by", "approval_rejected_at", "approval_rejection_reason"]


FIGURE_READONLY = ["recorded_by", "recorded_at", "confirmed_by", "confirmed_at", "rejected_by", "rejected_at", "rejection_reason"]


@admin.register(CapitalPosition)
class CapitalPositionAdmin(admin.ModelAdmin):
    list_display = ["entity", "period_end", "available_capital", "required_capital", "confirmed_at"]
    readonly_fields = FIGURE_READONLY  # MC13 confirmation happens in the portal only


@admin.register(KriReading)
class KriReadingAdmin(admin.ModelAdmin):
    list_display = ["kri", "period_end", "value", "confirmed_at"]
    readonly_fields = FIGURE_READONLY
