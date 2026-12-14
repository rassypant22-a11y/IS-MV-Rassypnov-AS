"""Pure domain rules; intentionally independent of Django and the database."""
from datetime import datetime
from typing import Mapping, Any

REQUIRED_DOCUMENT_FIELDS = ("document_number", "document_type", "case_number", "department", "document_date", "direction")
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
    pass

def validate_document_payload(data: Mapping[str, Any]) -> dict:
    missing = [field for field in REQUIRED_DOCUMENT_FIELDS if data.get(field) in (None, "")]
    if missing:
        raise ValidationError("Не заполнены обязательные поля: " + ", ".join(missing))
    if data["direction"] not in {"OUTGOING", "INCOMING"}:
        raise ValidationError("Недопустимое направление документа")
    if not isinstance(data["document_number"], str) or len(data["document_number"]) > 128:
        raise ValidationError("Номер документа должен содержать не более 128 символов")
    return {k: (v.strip() if isinstance(v, str) else v) for k, v in data.items()}

def duplicate_score(*, same_external_id=False, same_number=False, same_date=False, same_type=False, same_department=False):
    """Return 0..100 weighted similarity; identity and number are most significant."""
    score = 45*bool(same_external_id) + 25*bool(same_number) + 10*bool(same_date) + 10*bool(same_type) + 10*bool(same_department)
    return round(score, 2)

def deadline_state(due_at: datetime, now: datetime, warning_hours: int, is_final: bool=False) -> tuple[str, float]:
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

def average_processing_hours(durations_hours: list[float]) -> float | None:
    values = [float(x) for x in durations_hours if x is not None and x >= 0]
    return round(sum(values) / len(values), 2) if values else None

def overdue_percent(overdue: int, total: int) -> float:
    return round((overdue / total) * 100, 2) if total else 0.0
