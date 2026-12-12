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
    # MC14: approval is set in the portal by the company secretary against a passed resolution.
    readonly_fields = ["status", "approved_on", "approving_resolution", "approval_proposed_by", "approval_proposed_at",
                       "board_approved_by", "board_approved_at", "approval_rejected_by", "approval_rejected_at",
                       "approval_rejection_reason"]


@admin.register(TrainingRecord)
class TrainingRecordAdmin(admin.ModelAdmin):
    list_display = ["user", "title", "hours", "completed_on", "verified"]
    readonly_fields = ["verified", "submitted_at", "verified_by", "verified_at", "rejected_by", "rejected_at",
                       "rejection_reason"]  # MC12 verification happens in the portal only


for model in (PolicyAttestation, ConflictDeclaration, GiftRegisterEntry, FitAndProperAssessment):
    admin.site.register(model)
