"""Django views for the IS-MV document registry.

This is a replacement for the corresponding Lab 5 view fragment. If the
project's current views.py contains additional views, merge document_list()
into it rather than deleting those unrelated views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render

from .models import Document, Department
from .query_filters import InvalidDocumentFilter, apply_document_filters


@login_required
@permission_required("documents.view_document", raise_exception=True)
def document_list(request):
    queryset = Document.objects.select_related(
        "status", "department", "court_case", "document_type"
    ).all()

    try:
        queryset = apply_document_filters(queryset, request.GET)
    except InvalidDocumentFilter as exc:
        messages.error(request, str(exc))
        # Do not show an unfiltered list after a malformed date parameter.
        queryset = queryset.none()

    context = {
        "documents": queryset.order_by("-document_date", "-registered_at")[:250],
        "departments": Department.objects.filter(is_active=True).order_by("name"),
        "filters": {
            "q": request.GET.get("q", ""),
            "date": request.GET.get("date", request.GET.get("document_date", "")),
            "date_from": request.GET.get("date_from", ""),
            "date_to": request.GET.get("date_to", ""),
            "case": request.GET.get("case", request.GET.get("case_number", "")),
            "department": request.GET.get("department", ""),
            "status": request.GET.get("status", ""),
        },
    }
    return render(request, "monitoring/document_list.html", context)
