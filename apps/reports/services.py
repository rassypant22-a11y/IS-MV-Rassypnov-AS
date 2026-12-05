"""Aggregated metrics for the reporting subsystem."""
from apps.documents import domain
from apps.documents.models import Document


def build_summary_report(date_from=None, date_to=None, department_code=None):
    qs = Document.objects.select_related("status", "department")
    if date_from:
        qs = qs.filter(registered_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(registered_at__date__lte=date_to)
    if department_code:
        qs = qs.filter(department__code=department_code)
    docs = list(qs)
    total = len(docs)
    overdue = sum(1 for doc in docs if doc.status.code == "OVERDUE")
    durations = [
        (doc.completed_at - doc.sent_at).total_seconds() / 3600
        for doc in docs
        if doc.sent_at and doc.completed_at and doc.completed_at >= doc.sent_at
    ]
    by_status = {}
    for doc in docs:
        by_status[doc.status.name] = by_status.get(doc.status.name, 0) + 1
    return {
        "total": total,
        "overdue": overdue,
        "overdue_percent": domain.overdue_percent(overdue, total),
        "average_processing_hours": domain.average_processing_hours(durations),
        "by_status": by_status,
    }
