from datetime import date
from django.contrib.auth.models import User
from django.db import DataError
from django.test import TestCase
from apps.documents.models import CourtCase, Department, DocumentType, DocumentStatus, Document
from apps.documents.services import register_document, register_document_batch
from apps.documents.domain import ValidationError
from apps.monitoring.models import AuditLog, DocumentEvent
from apps.reports.services import build_summary_report

class IntegrityTests(TestCase):
    def setUp(self):
        self.actor = User.objects.create_user("operator")
        CourtCase.objects.create(case_number="TEST-01", category="CIVIL", opened_on=date(2026,1,1))
        Department.objects.create(code="MVD", name="MVD", kind="MVD")
        DocumentType.objects.create(code="REQUEST", name="Request")
        DocumentStatus.objects.create(code="REGISTERED", name="Registered")
        self.base = dict(document_type="REQUEST", case_number="TEST-01", department="MVD", direction="OUTGOING", document_date=date(2026,12,1))
        self.original = register_document(dict(self.base, document_number="INITIAL", external_id="initial"), self.actor)

    def snapshot(self):
        return (list(Document.objects.order_by("pk").values()),
                list(DocumentEvent.objects.order_by("pk").values()),
                list(AuditLog.objects.order_by("pk").values()))

    def test_rollback_invalid_payload_in_batch(self):
        before = self.snapshot()
        with self.assertRaises(ValidationError):
            register_document_batch([dict(self.base, document_number="FIRST", external_id="first"),
                                     dict(self.base, document_number="  ")], self.actor)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(Document.objects.count(), 1)

    def test_rollback_database_error_after_first_insert(self):
        before = self.snapshot()
        with self.assertRaises(DataError):
            register_document_batch([dict(self.base, document_number="FIRST", external_id="first"),
                                     dict(self.base, document_number="SECOND", source="X"*200)], self.actor)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual((Document.objects.count(), DocumentEvent.objects.count(), AuditLog.objects.count()), (1,1,1))

    def test_summary_counts_all_records(self):
        result = build_summary_report()
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["sent_requests"], 0)
        self.assertEqual(result["errors"], 0)
        self.assertEqual(result["received_responses"], 0)
