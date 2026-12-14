"""Event history and audit trail for document monitoring."""
import uuid
from django.conf import settings
from django.db import models
from django.db.models import Q

class DocumentEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="events")
    status = models.ForeignKey("documents.DocumentStatus", on_delete=models.PROTECT)
    event_code = models.CharField(max_length=64)
    happened_at = models.DateTimeField()
    source = models.CharField(max_length=32)
    source_event_id = models.CharField(max_length=128, null=True, blank=True)
    details = models.JSONField(default=dict, blank=True)
    class Meta:
        db_table = "document_event"
        ordering = ["happened_at", "id"]
        constraints = [models.UniqueConstraint(fields=["source", "source_event_id"], condition=Q(source_event_id__isnull=False), name="uq_event_source_id")]
        indexes = [models.Index(fields=["document", "happened_at"], name="ix_event_doc_time")]

class AuditLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="ismv_audit_entries")
    action = models.CharField(max_length=64)
    object_type = models.CharField(max_length=64)
    object_id = models.CharField(max_length=64)
    result = models.CharField(max_length=16, default="SUCCESS")
    occurred_at = models.DateTimeField(auto_now_add=True)
    details = models.JSONField(default=dict, blank=True)
    class Meta:
        db_table = "audit_log"
        ordering = ["-occurred_at"]
        indexes = [models.Index(fields=["object_type", "object_id"], name="ix_audit_object"), models.Index(fields=["occurred_at"], name="ix_audit_time")]
