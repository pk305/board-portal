from django.contrib import admin

from .models import (
    ConflictDeclaration,
    FitAndProperAssessment,
    GiftRegisterEntry,
    Policy,
    PolicyAttestation,
    RegulatoryObligation,
    TrainingRecord,
)


@admin.register(RegulatoryObligation)
class ObligationAdmin(admin.ModelAdmin):
    list_display = ["title", "entity", "regulator", "frequency", "due_date", "status", "owner"]
    list_filter = ["regulator", "status", "frequency", "entity"]


@admin.register(Policy)
class PolicyAdmin(admin.ModelAdmin):
    list_display = ["code", "title", "entity", "version", "status", "next_review_on"]
    list_filter = ["status", "entity"]


for model in (PolicyAttestation, ConflictDeclaration, GiftRegisterEntry, TrainingRecord, FitAndProperAssessment):
    admin.site.register(model)
