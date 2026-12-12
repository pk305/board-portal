from django.contrib import admin

from .models import EvaluationCycle, EvaluationQuestion


class QuestionInline(admin.TabularInline):
    model = EvaluationQuestion
    extra = 0


@admin.register(EvaluationCycle)
class EvaluationCycleAdmin(admin.ModelAdmin):
    list_display = ["title", "board", "kind", "year", "status", "anonymous"]
    inlines = [QuestionInline]
