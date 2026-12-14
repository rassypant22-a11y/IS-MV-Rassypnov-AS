"""Pure domain rules for IS-MV document processing.

This module is intentionally independent of Django/ORM to keep its rules
unit-testable. It replaces the domain.py fragment documented for Lab 5.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Mapping

REQUIRED_DOCUMENT_FIELDS = (
    "document_number",
    "document_type",
    "case_number",
    "department",
    "document_date",
    "direction",
)

ALLOWED_TRANSITIONS = {
    "NEW": {"REGISTERED", "ERROR"},
    "REGISTERED": {"SENT", "ERROR", "NEEDS_REVIEW"},
    "NEEDS_REVIEW": {"REGISTERED", "ERROR"},
    "SENT": {"DELIVERED", "RESPONSE_RECEIVED", "ERROR", "OVERDUE"},
    "DELIVERED": {"RESPONSE_RECEIVED", "CLOSED", "OVERDUE"},
    "RESPONSE_RECEIVED": {"CLOSED"},
    "OVERDUE": {"DELIVERED", "RESPONSE_RECEIVED", "CLOSED"},
    "ERROR": {"REGISTERED"},
    "CLOSED": set(),
}


class ValidationError(ValueError):
    """Raised when an incoming document payload violates domain rules."""


def validate_document_payload(data: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize and validate a document payload before persistence.

    All text fields are stripped before required-field validation. Direction is
    normalized to the database values INCOMING/OUTGOING. Dates may be supplied
    as ``datetime.date`` or as an ISO string (YYYY-MM-DD).
    """
    if not isinstance(data, Mapping):
        raise ValidationError("Ожидается набор реквизитов документа")

    normalized: dict[str, Any] = {
        key: (value.strip() if isinstance(value, str) else value)
        for key, value in data.items()
    }

    missing = [
        field for field in REQUIRED_DOCUMENT_FIELDS
        if normalized.get(field) is None or normalized.get(field) == ""
    ]
    if missing:
        raise ValidationError("Не заполнены обязательные поля: " + ", ".join(missing))

    for field in ("document_number", "document_type", "case_number", "department"):
        if not isinstance(normalized[field], str):
            raise ValidationError(f"Поле {field} должно быть строковым")

    if len(normalized["document_number"]) > 128:
        raise ValidationError("Номер документа должен содержать не более 128 символов")

    direction = normalized["direction"]
    if not isinstance(direction, str):
        raise ValidationError("Направление документа должно быть строковым")
    normalized["direction"] = direction.upper()
    if normalized["direction"] not in {"INCOMING", "OUTGOING"}:
        raise ValidationError("Недопустимое направление документа")

    document_date = normalized["document_date"]
    if isinstance(document_date, datetime):
        normalized["document_date"] = document_date.date()
    elif isinstance(document_date, date):
        pass
    elif isinstance(document_date, str):
        try:
            date.fromisoformat(document_date)
        except ValueError as exc:
            raise ValidationError("Дата документа должна иметь формат ГГГГ-ММ-ДД") from exc
    else:
        raise ValidationError("Некорректный тип даты документа")

    return normalized


def duplicate_score(
    *,
    same_external_id: bool = False,
    same_number: bool = False,
    same_date: bool = False,
    same_type: bool = False,
    same_department: bool = False,
) -> float:
    """Calculate a 0..100 similarity score; a match is only a review candidate."""
    score = (
        45 * bool(same_external_id)
        + 25 * bool(same_number)
        + 10 * bool(same_date)
        + 10 * bool(same_type)
        + 10 * bool(same_department)
    )
    return round(float(score), 2)


def deadline_state(
    due_at: datetime,
    now: datetime,
    warning_hours: int,
    is_final: bool = False,
) -> tuple[str, float]:
    if is_final:
        return "CLOSED", 0.0
    hours_left = (due_at - now).total_seconds() / 3600
    if hours_left < 0:
        return "OVERDUE", hours_left
    if hours_left <= warning_hours:
        return "WARNING", hours_left
    return "NORMAL", hours_left


def transition_allowed(old_status: str, new_status: str) -> bool:
    if old_status == new_status:
        return True
    return new_status in ALLOWED_TRANSITIONS.get(old_status, set())


def average_processing_hours(durations_hours: list[float | None]) -> float | None:
    values = [float(value) for value in durations_hours if value is not None and value >= 0]
    return round(sum(values) / len(values), 2) if values else None


def overdue_percent(overdue: int, total: int) -> float:
    return round((overdue / total) * 100, 2) if total else 0.0
