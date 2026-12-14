"""Master data and registered interdepartmental documents."""
import uuid
from django.conf import settings
from django.db import models
from django.db.models import F, Q

class Department(models.Model):
    class Kind(models.TextChoices):
        MVD = "MVD", "МВД России"
        FSSP = "FSSP", "ФССП России"
        OTHER = "OTHER", "Иное ведомство"
    code = models.CharField(max_length=16, unique=True)
    name = models.CharField(max_length=150)
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.OTHER)
    is_active = models.BooleanField(default=True)
    class Meta:
        db_table = "department"
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(kind__in=["MVD", "FSSP", "OTHER"]),
                name="ck_department_kind",
            ),
        ]
    def __str__(self): return self.name

class CourtCase(models.Model):
    class Category(models.TextChoices):
        CIVIL = "CIVIL", "Гражданское"
        CRIMINAL = "CRIMINAL", "Уголовное"
        ADMIN = "ADMIN", "Административное"
        OTHER = "OTHER", "Иное"
    case_number = models.CharField(max_length=64, unique=True)
    category = models.CharField(max_length=12, choices=Category.choices)
    opened_on = models.DateField()
    closed_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = "court_case"
        ordering = ["-opened_on", "case_number"]
        constraints = [
            models.CheckConstraint(
                condition=Q(category__in=["CIVIL", "CRIMINAL", "ADMIN", "OTHER"]),
                name="ck_court_case_category",
            ),
            models.CheckConstraint(
                condition=Q(closed_on__isnull=True) | Q(closed_on__gte=F("opened_on")),
                name="ck_court_case_dates",
            ),
        ]
    def __str__(self): return self.case_number

class DocumentType(models.Model):
    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    class Meta:
        db_table = "document_type"
        ordering = ["name"]
    def __str__(self): return self.name

class DocumentStatus(models.Model):
    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=80)
    is_final = models.BooleanField(default=False)
    class Meta:
        db_table = "document_status"
        ordering = ["id"]
    def __str__(self): return self.name

class DeadlineRule(models.Model):
    document_type = models.ForeignKey(DocumentType, on_delete=models.PROTECT, related_name="deadline_rules")
    department = models.ForeignKey(Department, on_delete=models.PROTECT, null=True, blank=True)
    duration_hours = models.PositiveIntegerField(default=24)
    warning_hours = models.PositiveIntegerField(default=24)
    is_active = models.BooleanField(default=True)
    class Meta:
        db_table = "deadline_rule"
        constraints = [
            models.UniqueConstraint(fields=["document_type", "department"], name="uq_deadline_type_dept"),
            models.CheckConstraint(condition=Q(duration_hours__gt=0), name="ck_deadline_duration_positive"),
            models.CheckConstraint(condition=Q(warning_hours__gte=0), name="ck_deadline_warning_nonnegative"),
        ]
    def __str__(self): return f"{self.document_type} — {self.duration_hours} ч."

class Document(models.Model):
    class Direction(models.TextChoices):
        OUTGOING = "OUTGOING", "Исходящий"
        INCOMING = "INCOMING", "Входящий"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    external_id = models.CharField(max_length=128, null=True, blank=True)
    document_number = models.CharField(max_length=128)
    document_type = models.ForeignKey(DocumentType, on_delete=models.PROTECT, related_name="documents")
    court_case = models.ForeignKey(CourtCase, on_delete=models.PROTECT, related_name="documents")
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="documents")
    direction = models.CharField(max_length=8, choices=Direction.choices)
    status = models.ForeignKey(DocumentStatus, on_delete=models.PROTECT, related_name="documents")
    document_date = models.DateField()
    registered_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    responsible_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="responsible_documents", null=True, blank=True)
    source = models.CharField(max_length=32, default="MANUAL")
    checksum = models.CharField(max_length=64, null=True, blank=True)
    linked_document = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True, related_name="linked_responses")
    needs_review = models.BooleanField(default=False)
    description = models.CharField(max_length=500, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    class Meta:
        db_table = "document"
        ordering = ["-registered_at"]
        indexes = [
            models.Index(fields=["status", "due_at"], name="ix_doc_status_due"),
            models.Index(fields=["court_case", "document_date"], name="ix_doc_case_date"),
            models.Index(fields=["department", "registered_at"], name="ix_doc_dept_reg"),
            models.Index(fields=["document_number", "document_date"], name="ix_doc_num_date"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["external_id"],
                condition=Q(external_id__isnull=False),
                name="uq_document_external_id",
            ),
            models.CheckConstraint(
                condition=Q(direction__in=["OUTGOING", "INCOMING"]),
                name="ck_document_direction",
            ),
        ]
    def __str__(self): return f"{self.document_number} ({self.pk})"

class DuplicateCandidate(models.Model):
    class ReviewStatus(models.TextChoices):
        PENDING = "PENDING", "Требует проверки"
        CONFIRMED = "CONFIRMED", "Подтверждено"
        REJECTED = "REJECTED", "Не является дубликатом"
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="duplicate_matches")
    candidate_document = models.ForeignKey(Document, on_delete=models.PROTECT, related_name="matched_by")
    score = models.DecimalField(max_digits=5, decimal_places=2)
    matched_fields = models.JSONField(default=list)
    review_status = models.CharField(max_length=12, choices=ReviewStatus.choices, default=ReviewStatus.PENDING)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "duplicate_candidate"
        constraints = [
            models.UniqueConstraint(fields=["document", "candidate_document"], name="uq_duplicate_pair"),
            models.CheckConstraint(
                condition=Q(score__gte=0) & Q(score__lte=100),
                name="ck_duplicate_score_range",
            ),
            models.CheckConstraint(
                condition=~Q(document=F("candidate_document")),
                name="ck_duplicate_documents_different",
            ),
            models.CheckConstraint(
                condition=Q(review_status__in=["PENDING", "CONFIRMED", "REJECTED"]),
                name="ck_duplicate_review_status",
            ),
        ]
