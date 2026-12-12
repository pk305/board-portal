from django.contrib import admin

from .models import Document, DocumentVersion, Folder


class VersionInline(admin.TabularInline):
    model = DocumentVersion
    extra = 0
    readonly_fields = ["version_number", "file_name", "mime_type", "size_bytes", "sha256", "created_at"]


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ["title", "doc_type", "board", "meeting", "classification", "retention_until", "legal_hold"]
    list_filter = ["doc_type", "classification", "legal_hold"]
    search_fields = ["title"]
    inlines = [VersionInline]


admin.site.register(Folder)
