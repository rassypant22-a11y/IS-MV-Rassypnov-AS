"""Reproducible domain/query/export scenario tests for the Lab 6 package."""
import unittest
from datetime import datetime, timedelta

from apps.documents import domain
from apps.documents.query_filters import apply_document_filters
from apps.reports.exporters import csv_bytes, xlsx_bytes


class FakeQuerySet:
    def __init__(self, calls=None):
        self.calls = list(calls or [])
    def filter(self, **kwargs):
        return FakeQuerySet(self.calls + [kwargs])


VALID = {
    "document_number": "ИС-15/26", "document_type": "REQUEST",
    "case_number": "А12-345/2026", "department": "MVD",
    "document_date": "2026-12-01", "direction": "OUTGOING",
}


class UserScenarioTests(unittest.TestCase):
    def test_pt01_register_valid_document_payload(self):
        self.assertEqual(domain.validate_document_payload(VALID)["document_number"], "ИС-15/26")

    def test_pt02_reject_missing_or_whitespace_data(self):
        for value in (None, "", "   "):
            with self.subTest(value=value):
                with self.assertRaises(domain.ValidationError):
                    domain.validate_document_payload(dict(VALID, case_number=value))

    def test_pt03_find_duplicate_candidate_without_auto_deletion(self):
        score = domain.duplicate_score(same_external_id=True, same_number=True)
        self.assertEqual(score, 70.0)
        self.assertGreaterEqual(score, 65)

    def test_pt04_validate_delivery_status_transition(self):
        self.assertTrue(domain.transition_allowed("SENT", "DELIVERED"))
        self.assertFalse(domain.transition_allowed("CLOSED", "SENT"))

    def test_pt05_check_warning_and_overdue_deadlines(self):
        now = datetime(2026, 12, 14, 12, 0)
        self.assertEqual(domain.deadline_state(now + timedelta(hours=48), now, 24)[0], "NORMAL")
        self.assertEqual(domain.deadline_state(now + timedelta(hours=24), now, 24)[0], "WARNING")
        self.assertEqual(domain.deadline_state(now - timedelta(hours=1), now, 24)[0], "OVERDUE")

    def test_pt06_search_by_date_and_case_number(self):
        result = apply_document_filters(FakeQuerySet(), {
            "date": "2026-12-01", "case": "А12-345/2026"
        })
        self.assertEqual(result.calls, [
            {"court_case__case_number__icontains": "А12-345/2026"},
            {"document_date": __import__("datetime").date(2026, 12, 1)},
        ])

    def test_pt07_export_report_to_csv_and_xlsx(self):
        report = {"rows": [{"Ведомство": "МВД", "Запросы": 12}]}
        self.assertIn(b"\xef\xbb\xbf", csv_bytes(report))
        self.assertTrue(xlsx_bytes(report).startswith(b"PK"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
