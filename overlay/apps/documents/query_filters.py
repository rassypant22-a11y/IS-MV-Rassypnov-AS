"""Reusable, testable QuerySet filters for the IS-MV document registry."""
from __future__ import annotations

from datetime import date
from typing import Any, Mapping


class InvalidDocumentFilter(ValueError):
    """Raised for a malformed date filter instead of silently widening results."""


def _get(params: Mapping[str, Any], *names: str) -> str:
    for name in names:
        value = params.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _parse_date(value: str, label: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise InvalidDocumentFilter(
            f"Параметр «{label}» должен иметь формат ГГГГ-ММ-ДД"
        ) from exc


def apply_document_filters(queryset, params: Mapping[str, Any]):
    """Apply the filters required by ФТ-08 to a Document QuerySet.

    Supported query parameters:
      q / number       — partial document number;
      date             — exact document date;
      date_from/date_to— inclusive date range;
      case / case_number — partial court-case number;
      department       — department code;
      status           — status code.

    The field paths match Lab 5's documented ORM relationships:
    Document.court_case, Document.department, Document.status and
    Document.document_date.
    """
    status = _get(params, "status")
    department = _get(params, "department")
    number = _get(params, "q", "number")
    case_number = _get(params, "case", "case_number")

    if status:
        queryset = queryset.filter(status__code=status)
    if department:
        queryset = queryset.filter(department__code=department)
    if number:
        queryset = queryset.filter(document_number__icontains=number)
    if case_number:
        queryset = queryset.filter(court_case__case_number__icontains=case_number)

    exact_date = _parse_date(_get(params, "date", "document_date"), "date")
    date_from = _parse_date(_get(params, "date_from"), "date_from")
    date_to = _parse_date(_get(params, "date_to"), "date_to")

    if exact_date:
        queryset = queryset.filter(document_date=exact_date)
    if date_from:
        queryset = queryset.filter(document_date__gte=date_from)
    if date_to:
        queryset = queryset.filter(document_date__lte=date_to)
    if date_from and date_to and date_from > date_to:
        raise InvalidDocumentFilter("Начальная дата не может быть позже конечной")

    return queryset
