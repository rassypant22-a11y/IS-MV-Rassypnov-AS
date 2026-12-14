import unittest
from datetime import date, datetime, timedelta

from apps.documents import domain


VALID = {
    "document_number": "  ИС-15/26  ",
    "document_type": "REQUEST",
    "case_number": "А12-345/2026",
    "department": "MVD",
    "document_date": "2026-12-01",
    "direction": " outgoing ",
}


class DocumentValidationTests(unittest.TestCase):
    def test_valid_payload_is_trimmed_and_direction_uppercased(self):
        result = domain.validate_document_payload(VALID)
        self.assertEqual(result["document_number"], "ИС-15/26")
        self.assertEqual(result["direction"], "OUTGOING")

    def test_all_required_whitespace_only_fields_are_rejected(self):
        for field in domain.REQUIRED_DOCUMENT_FIELDS:
            with self.subTest(field=field):
                data = dict(VALID, **{field: "   "})
                with self.assertRaises(domain.ValidationError):
                    domain.validate_document_payload(data)

    def test_missing_field_is_rejected(self):
        data = dict(VALID)
        del data["case_number"]
        with self.assertRaises(domain.ValidationError):
            domain.validate_document_payload(data)

    def test_invalid_direction_is_rejected(self):
        with self.assertRaises(domain.ValidationError):
            domain.validate_document_payload(dict(VALID, direction="SIDEWAYS"))

    def test_document_number_limit_is_enforced(self):
        with self.assertRaises(domain.ValidationError):
            domain.validate_document_payload(dict(VALID, document_number="X" * 129))

    def test_invalid_iso_date_is_rejected(self):
        with self.assertRaises(domain.ValidationError):
            domain.validate_document_payload(dict(VALID, document_date="01.12.2026"))

    def test_date_object_is_supported(self):
        result = domain.validate_document_payload(dict(VALID, document_date=date(2026, 12, 1)))
        self.assertEqual(result["document_date"], date(2026, 12, 1))

    def test_non_string_document_number_is_rejected(self):
        with self.assertRaises(domain.ValidationError):
            domain.validate_document_payload(dict(VALID, document_number=123))


class DuplicateScoreTests(unittest.TestCase):
    def test_all_matches_score_100(self):
        self.assertEqual(domain.duplicate_score(
            same_external_id=True, same_number=True, same_date=True,
            same_type=True, same_department=True,
        ), 100.0)

    def test_external_id_and_number_score_70(self):
        self.assertEqual(domain.duplicate_score(same_external_id=True, same_number=True), 70.0)

    def test_no_matches_score_zero(self):
        self.assertEqual(domain.duplicate_score(), 0.0)

    def test_arguments_are_keyword_only(self):
        with self.assertRaises(TypeError):
            domain.duplicate_score(True, True)


class DeadlineTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 14, 12, 0)

    def test_normal(self):
        self.assertEqual(domain.deadline_state(self.now + timedelta(hours=48), self.now, 24), ("NORMAL", 48.0))

    def test_warning_boundary(self):
        self.assertEqual(domain.deadline_state(self.now + timedelta(hours=24), self.now, 24), ("WARNING", 24.0))

    def test_overdue(self):
        state, hours = domain.deadline_state(self.now - timedelta(hours=2), self.now, 24)
        self.assertEqual(state, "OVERDUE")
        self.assertAlmostEqual(hours, -2.0)

    def test_final(self):
        self.assertEqual(domain.deadline_state(self.now, self.now, 24, is_final=True), ("CLOSED", 0.0))


class TransitionAndMetricTests(unittest.TestCase):
    def test_registered_to_sent(self):
        self.assertTrue(domain.transition_allowed("REGISTERED", "SENT"))

    def test_closed_to_sent(self):
        self.assertFalse(domain.transition_allowed("CLOSED", "SENT"))

    def test_same_status(self):
        self.assertTrue(domain.transition_allowed("SENT", "SENT"))

    def test_processing_average(self):
        self.assertEqual(domain.average_processing_hours([2, 4, None, -1]), 3.0)

    def test_empty_processing_average(self):
        self.assertIsNone(domain.average_processing_hours([None, -1]))

    def test_overdue_percentage(self):
        self.assertEqual(domain.overdue_percent(2, 8), 25.0)

    def test_zero_denominator(self):
        self.assertEqual(domain.overdue_percent(0, 0), 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
