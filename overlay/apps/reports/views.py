"""JSON, CSV and XLSX report endpoints for IS-MV."""
from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpResponse, JsonResponse

from .exporters import csv_bytes, xlsx_bytes
from .services import build_summary_report


def _build_report(request):
    return build_summary_report(
        request.GET.get("date_from"),
        request.GET.get("date_to"),
        request.GET.get("department"),
    )


@login_required
@permission_required("documents.view_document", raise_exception=True)
def report_json(request):
    report = _build_report(request)
    return JsonResponse(report, json_dumps_params={"ensure_ascii": False})


@login_required
@permission_required("documents.view_document", raise_exception=True)
def report_export(request):
    """Export the same filtered summary as CSV or XLSX.

    Example: /reports/export/?date_from=2026-01-01&date_to=2026-01-31&format=xlsx
    The endpoint uses the same permission as the existing report_json view.
    """
    export_format = request.GET.get("format", "csv").strip().lower()
    if export_format not in {"csv", "xlsx"}:
        return JsonResponse(
            {"error": "Недопустимый формат. Используйте csv или xlsx."},
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )

    report = _build_report(request)
    if export_format == "xlsx":
        response = HttpResponse(
            xlsx_bytes(report),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        filename = "ismv_report.xlsx"
    else:
        response = HttpResponse(csv_bytes(report), content_type="text/csv; charset=utf-8")
        filename = "ismv_report.csv"

    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response["X-Content-Type-Options"] = "nosniff"
    return response
