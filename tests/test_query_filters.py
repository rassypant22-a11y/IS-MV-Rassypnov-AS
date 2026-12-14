import unittest
from datetime import date

from apps.documents.query_filters import InvalidDocumentFilter, apply_document_filters


class FakeQuerySet:
    def __init__(self, calls=None):
        self.calls = list(calls or [])

    def filter(self, **kwargs):
        return FakeQuerySet(self.calls + [kwargs])


class DocumentFilterTests(unittest.TestCase):
    def test_search_by_number(self):
        result = apply_document_filters(FakeQuerySet(), {"q": "ИС-15"})
        self.assertEqual(result.calls, [{"document_number__icontains": "ИС-15"}])

    def test_search_by_case_number(self):
        result = apply_document_filters(FakeQuerySet(), {"case": "А12-345"})
        self.assertEqual(result.calls, [{"court_case__case_number__icontains": "А12-345"}])

    def test_exact_date(self):
        result = apply_document_filters(FakeQuerySet(), {"date": "2026-12-01"})
        self.assertEqual(result.calls, [{"document_date": date(2026, 12, 1)}])

    def test_date_range(self):
        result = apply_document_filters(FakeQuerySet(), {
            "date_from": "2026-12-01", "date_to": "2026-12-31"
        })
        self.assertEqual(result.calls, [
            {"document_date__gte": date(2026, 12, 1)},
            {"document_date__lte": date(2026, 12, 31)},
        ])

    def test_all_supported_filters(self):
        result = apply_document_filters(FakeQuerySet(), {
            "status": "SENT", "department": "MVD", "q": "15",
            "case_number": "А12", "date": "2026-12-01",
        })
        self.assertEqual(len(result.calls), 5)
        self.assertEqual(result.calls[0], {"status__code": "SENT"})
        self.assertEqual(result.calls[1], {"department__code": "MVD"})

    def test_invalid_date_is_not_silently_ignored(self):
        with self.assertRaises(InvalidDocumentFilter):
            apply_document_filters(FakeQuerySet(), {"date": "01.12.2026"})

    def test_reversed_date_range_is_rejected(self):
        with self.assertRaises(InvalidDocumentFilter):
            apply_document_filters(FakeQuerySet(), {
                "date_from": "2026-12-31", "date_to": "2026-12-01"
            })

    def test_empty_filters_leave_queryset_unchanged(self):
        result = apply_document_filters(FakeQuerySet(), {})
        self.assertEqual(result.calls, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
