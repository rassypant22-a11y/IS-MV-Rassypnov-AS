from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render
from apps.documents.models import Document
from apps.notifications.models import Notification
from apps.reports.services import build_summary_report


@login_required
@permission_required("documents.view_document", raise_exception=True)
def dashboard(request):
    summary = build_summary_report()
    recent = Document.objects.select_related("status", "department").order_by("-registered_at")[:10]
    notifications = Notification.objects.filter(
        recipient=request.user, read_at__isnull=True
    ).select_related("document")[:10]
    return render(request, "monitoring/dashboard.html", {
        "summary": summary, "recent": recent, "notifications": notifications
    })
