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


admin.site.register(CapitalPosition)
admin.site.register(KriReading)
