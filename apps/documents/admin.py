from django.contrib import admin
from .models import (CourtCase, DeadlineRule, Department, Document, DocumentStatus,
                     DocumentType, DuplicateCandidate)

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("document_number", "document_type", "court_case", "department", "status", "registered_at", "due_at", "needs_review")
    list_filter = ("direction", "status", "department", "document_type", "needs_review")
    search_fields = ("document_number", "external_id", "court_case__case_number")
    readonly_fields = ("id", "registered_at")

admin.site.register([CourtCase, DeadlineRule, Department, DocumentStatus, DocumentType, DuplicateCandidate])
