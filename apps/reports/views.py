"""JSON, CSV and XLSX report endpoints for IS-MV."""
from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django import forms
from apps.documents.models import Department

from .exporters import csv_bytes, xlsx_bytes
from .services import build_summary_report


class ReportFilter(forms.Form):
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={"type":"date"}), label="Дата регистрации с")
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={"type":"date"}), label="Дата регистрации по")
    department = forms.ChoiceField(required=False, label="Ведомство")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["department"].choices = [("", "Все ведомства")] + list(Department.objects.order_by("name").values_list("code", "name"))

    def clean(self):
        data = super().clean()
        if data.get("date_from") and data.get("date_to") and data["date_from"] > data["date_to"]:
            raise forms.ValidationError("Начальная дата не может быть позже конечной")
        return data


def _build_report(request):
    form = ReportFilter(request.GET)
    if not form.is_valid():
        raise ValueError("Некорректные параметры отчёта")
    data = form.cleaned_data
    return build_summary_report(data["date_from"], data["date_to"], data["department"])


@login_required
@permission_required("documents.view_document", raise_exception=True)
def report_page(request):
    form = ReportFilter(request.GET)
    query = request.GET.copy()
    query.pop("format", None)
    report = _build_report(request) if form.is_valid() else None
    return render(request, "monitoring/report.html", {"form": form, "report": report, "query": query.urlencode()})


@login_required
@permission_required("documents.view_document", raise_exception=True)
def report_json(request):
    try:
        report = _build_report(request)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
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

    try:
        report = _build_report(request)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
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
