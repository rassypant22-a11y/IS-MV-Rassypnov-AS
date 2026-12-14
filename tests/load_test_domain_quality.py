"""Reproducible CPU-only load checks for IS-MV domain functions.

Run from this package root:
    PYTHONPATH=overlay python tests/load_test_domain_quality.py

This intentionally tests domain calculations in memory. It does NOT measure
Django HTTP handling, ORM queries, PostgreSQL, or concurrent web users.
"""

from datetime import datetime, timedelta
from statistics import median
from time import perf_counter

from apps.documents import domain

SIZES = (10_000, 50_000, 100_000)
REPEATS = 5
NOW = datetime(2026, 12, 8, 12, 0, 0)


def measure(operation, count, repeats=REPEATS):
    timings = []
    check = None
    for _ in range(repeats):
        started = perf_counter()
        check = operation(count)
        timings.append(perf_counter() - started)
    elapsed = median(timings)
    rate = count / elapsed if elapsed else float("inf")
    return elapsed, rate, check


def validate_batch(count):
    for i in range(count):
        payload = {
            "document_number": f"ИС-{i:08d}",
            "document_type": "REQUEST",
            "case_number": "А12-345/2026",
            "department": "MVD",
            "document_date": "2026-12-01",
            "direction": "OUTGOING",
        }
        domain.validate_document_payload(payload)
    return count


def duplicate_batch(count):
    total_score = 0
    for i in range(count):
        total_score += domain.duplicate_score(
            same_external_id=(i % 5 == 0),
            same_number=(i % 3 == 0),
            same_date=(i % 2 == 0),
            same_type=True,
            same_department=(i % 4 == 0),
        )
    return total_score


def deadline_batch(count):
    totals = {"NORMAL": 0, "WARNING": 0, "OVERDUE": 0}
    for i in range(count):
        due_at = NOW + timedelta(hours=(i % 72) - 24)
        state, _ = domain.deadline_state(due_at, NOW, warning_hours=24)
        totals[state] += 1
    return totals


def metrics_batch(count):
    durations = [float((i % 48) + 1) for i in range(count)]
    overdue = sum(1 for i in range(count) if i % 7 == 0)
    return {
        "average_hours": domain.average_processing_hours(durations),
        "overdue_percent": domain.overdue_percent(overdue, count),
    }


OPERATIONS = (
    ("Проверка реквизитов", validate_batch),
    ("Расчёт оценки дубликата", duplicate_batch),
    ("Контроль сроков", deadline_batch),
    ("Расчёт показателей отчёта", metrics_batch),
)


def main():
    print("Операция;Количество;Медиана, с;Элементов/с;Контрольный результат")
    for count in SIZES:
        for label, fn in OPERATIONS:
            elapsed, rate, check = measure(fn, count)
            print(f"{label};{count};{elapsed:.6f};{rate:.0f};{check}")


if __name__ == "__main__":
    main()
