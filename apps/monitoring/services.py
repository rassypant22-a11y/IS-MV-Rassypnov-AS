"""Transactional services for event processing, deadlines and audit."""
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from apps.documents import domain
from apps.documents.models import Document, DocumentStatus
from .models import AuditLog, DocumentEvent


def write_audit(actor, action, obj, result="SUCCESS", **details):
    AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action, object_type=obj.__class__.__name__, object_id=str(obj.pk),
        result=result, details=details,
    )


@transaction.atomic
def process_event(document_id, *, status_code: str, event_code: str, source: str,
                 happened_at=None, source_event_id=None, details=None, actor=None):
    """Idempotently append an event and apply only permitted state transitions."""
    doc = Document.objects.select_for_update().select_related("status").get(pk=document_id)
    if source_event_id and DocumentEvent.objects.filter(
            source=source, source_event_id=source_event_id).exists():
        return doc, False
    new_status = DocumentStatus.objects.get(code=status_code)
    if not domain.transition_allowed(doc.status.code, new_status.code):
        raise domain.ValidationError(
            f"Недопустимый переход статуса: {doc.status.code} -> {new_status.code}"
        )
    event_time = happened_at or timezone.now()
    DocumentEvent.objects.create(
        document=doc, status=new_status, event_code=event_code,
        happened_at=event_time, source=source, source_event_id=source_event_id,
        details=details or {},
    )
    doc.status = new_status
    if new_status.code == "SENT" and doc.sent_at is None:
        doc.sent_at = event_time
    if new_status.is_final:
        doc.completed_at = event_time
    doc.save(update_fields=["status", "completed_at", "sent_at"])
    write_audit(actor, "DOCUMENT_EVENT", doc, event_code=event_code,
                status=new_status.code, source=source)
    if event_code in {"RESPONSE_RECEIVED", "TECHNICAL_ERROR", "DEADLINE_EXCEEDED"}:
        from apps.notifications.services import create_notification
        create_notification(doc, event_code,
                            f"По документу {doc.document_number}: {event_code}", actor=actor)
    return doc, True


@transaction.atomic
def update_status(document_id, status_code: str, actor=None, source="SYSTEM"):
    doc = Document.objects.select_for_update().select_related("status").get(pk=document_id)
    return process_event(doc.pk, status_code=status_code, event_code="STATUS_CHANGED",
                         source=source, actor=actor,
                         details={"previous_status": doc.status.code})


def check_deadlines(now=None):
    """Check pending documents and notify responsible employees about deadlines."""
    now = now or timezone.now()
    processed = {"warning": 0, "overdue": 0}
    qs = Document.objects.select_related("status", "responsible_user", "document_type", "department").filter(
        due_at__isnull=False, status__is_final=False
    )
    from apps.notifications.services import create_notification
    for doc in qs.iterator():
        rule = doc.document_type.deadline_rules.filter(is_active=True).filter(
            Q(department=doc.department) | Q(department__isnull=True)
        ).order_by("-department_id").first()
        warning_hours = rule.warning_hours if rule else 24
        state, hours_left = domain.deadline_state(
            doc.due_at, now, warning_hours, doc.status.is_final
        )
        if state == "WARNING":
            created = create_notification(
                doc, "DEADLINE_WARNING",
                f"До контрольного срока осталось {hours_left:.1f} ч."
            )
            processed["warning"] += int(created is not None)
        elif state == "OVERDUE":
            if doc.status.code != "OVERDUE" and domain.transition_allowed(doc.status.code, "OVERDUE"):
                process_event(doc.pk, status_code="OVERDUE", event_code="DEADLINE_EXCEEDED",
                              source="SCHEDULER")
                processed["overdue"] += 1
            else:
                created = create_notification(
                    doc, "DEADLINE_EXCEEDED", "Контрольный срок документа превышен"
                )
                processed["overdue"] += int(created is not None)
    return processed


def record_manual_audit(actor, action: str, object_type: str, object_id: str, details=None):
    return AuditLog.objects.create(
        actor=actor, action=action, object_type=object_type,
        object_id=str(object_id), details=details or {}
    )
