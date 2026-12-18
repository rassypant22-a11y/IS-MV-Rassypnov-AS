"""Controlled, synthetic test fixture only; refuses a non-empty registry."""
import os
from datetime import date, timedelta
from django.core.management import BaseCommand, CommandError, call_command
from django.contrib.auth.models import User, Group, Permission
from django.db import transaction
from django.utils import timezone
from apps.documents.models import CourtCase, Department, DocumentType, DocumentStatus, Document
from apps.monitoring.models import DocumentEvent

class Command(BaseCommand):
    help = "Create 9999 synthetic records in an empty Lab 7 test database"

    @transaction.atomic
    def handle(self, *args, **options):
        if os.getenv("ISMV_DEMO") != "1" or Document.objects.exists():
            raise CommandError("Use ISMV_DEMO=1 in a new empty test database only")
        password = os.environ["ISMV_DEMO_PASSWORD"]
        call_command("seed_reference_data")
        group, _ = Group.objects.get_or_create(name="Канцелярия (испытания)")
        group.permissions.set(Permission.objects.filter(content_type__app_label="documents", codename__in=["view_document", "add_document", "change_document"]))
        user = User.objects.create_user("lr7_operator", password=password)
        user.groups.add(group)
        User.objects.create_user("lr7_guest", password=password)
        case = CourtCase.objects.create(case_number="LR7-CASE-01", category="CIVIL", opened_on=date(2026, 1, 1))
        case2 = CourtCase.objects.create(case_number="LR7-CASE-02", category="CIVIL", opened_on=date(2026, 1, 1))
        mvd = Department.objects.get(code="MVD")
        fssp = Department.objects.get(code="FSSP")
        dtype = DocumentType.objects.get(code="REQUEST")
        sent = DocumentStatus.objects.get(code="SENT")
        registered = DocumentStatus.objects.get(code="REGISTERED")
        now = timezone.now()
        normal = []
        for i in range(9996):
            normal.append(Document(document_number=f"LOAD-{i:05d}", external_id=f"LOAD-{i:05d}", document_type=dtype,
                court_case=case if i%2==0 else case2, department=mvd if i%2==0 else fssp,
                direction="OUTGOING", status=registered, document_date=date(2026,12,1) if i%2==0 else date(2026,12,2),
                source="SYNTHETIC", responsible_user=user))
        Document.objects.bulk_create(normal, batch_size=500)
        for name, hours in [("LR7-NORMAL",48), ("LR7-WARNING",23), ("LR7-OVERDUE",-2)]:
            obj = Document.objects.create(document_number=name, external_id=name, document_type=dtype, court_case=case,
                department=mvd, direction="OUTGOING", status=sent, document_date=date(2026,12,3),
                sent_at=now-timedelta(days=1), due_at=now+timedelta(hours=hours), responsible_user=user)
            DocumentEvent.objects.create(document=obj, status=sent, event_code="SENT", source="SYNTHETIC", happened_at=now)
        self.stdout.write(f"Synthetic records: {Document.objects.count()}")
