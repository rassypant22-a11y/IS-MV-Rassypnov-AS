"""Aggregated report metrics over the complete filtered database selection."""
from django.db.models import Avg, Count, F, Q, DurationField, ExpressionWrapper
from apps.documents import domain
from apps.documents.models import Document


def build_summary_report(date_from=None, date_to=None, department_code=None):
    qs = Document.objects.all()
    if date_from:
        qs = qs.filter(registered_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(registered_at__date__lte=date_to)
    if department_code:
        qs = qs.filter(department__code=department_code)
    valid_duration = Q(sent_at__isnull=False, completed_at__isnull=False, completed_at__gte=F("sent_at"))
    duration = ExpressionWrapper(F("completed_at") - F("sent_at"), output_field=DurationField())
    values = qs.aggregate(
        total=Count("pk"),
        overdue=Count("pk", filter=Q(status__code="OVERDUE")),
        sent_requests=Count("pk", filter=Q(direction="OUTGOING", document_type__code="REQUEST", sent_at__isnull=False)),
        received_responses=Count("pk", filter=Q(direction="INCOMING", document_type__code="RESPONSE")),
        errors=Count("pk", filter=Q(status__code="ERROR")),
        avg_duration=Avg(duration, filter=valid_duration),
    )
    elapsed = values.pop("avg_duration")
    values["average_processing_hours"] = round(elapsed.total_seconds()/3600, 2) if elapsed is not None else None
    values["overdue_percent"] = domain.overdue_percent(values["overdue"], values["total"])
    values["by_status"] = {x["status__name"]: x["count"] for x in qs.order_by().values("status__name").annotate(count=Count("pk"))}
    return values
