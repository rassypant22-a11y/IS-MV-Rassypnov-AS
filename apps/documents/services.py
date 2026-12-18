"""Document intake, duplicate detection and response registration."""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from . import domain
from .models import (CourtCase, Department, Document, DocumentStatus,
                     DocumentType, DuplicateCandidate)
from apps.monitoring.models import DocumentEvent
from apps.monitoring.services import process_event, write_audit


class DuplicateReviewRequired(Exception):
    def __init__(self, candidates):
        self.candidates = candidates
        super().__init__("Обнаружены потенциальные дубликаты; требуется решение сотрудника")


def receive_information(source: str, payload: dict) -> dict:
    """Normalize metadata from a permitted connector or a manual form."""
    checked = domain.validate_document_payload(payload)
    checked["source"] = source or "MANUAL"
    checked["received_at"] = timezone.now().isoformat()
    return checked


def find_duplicate_candidates(payload: dict, threshold: int = 65):
    qs = Document.objects.filter(document_number__iexact=payload["document_number"])
    if payload.get("external_id"):
        qs = qs | Document.objects.filter(external_id=payload["external_id"])
    results = []
    for doc in qs.select_related("document_type", "department")[:200]:
        flags = {
            "same_external_id": bool(payload.get("external_id") and doc.external_id == payload.get("external_id")),
            "same_number": doc.document_number.casefold() == payload["document_number"].casefold(),
            "same_date": str(doc.document_date) == str(payload["document_date"]),
            "same_type": doc.document_type.code == payload["document_type"],
            "same_department": doc.department.code == payload["department"],
        }
        score = domain.duplicate_score(**flags)
        if score >= threshold:
            matched = [name for name, match in flags.items() if match]
            results.append((doc, Decimal(str(score)), matched))
    return results


@transaction.atomic
def register_document(payload: dict, actor, confirm_review: bool = False):
    """Validate, check duplicates and register; never silently delete or merge."""
    data = domain.validate_document_payload(payload)
    matches = find_duplicate_candidates(data)
    if matches and not confirm_review:
        raise DuplicateReviewRequired(matches)
    dtype = DocumentType.objects.get(code=data["document_type"], is_active=True)
    case = CourtCase.objects.get(case_number=data["case_number"])
    dept = Department.objects.get(code=data["department"], is_active=True)
    initial = DocumentStatus.objects.get(code="REGISTERED")
    document = Document.objects.create(
        external_id=data.get("external_id") or None,
        document_number=data["document_number"], document_type=dtype,
        court_case=case, department=dept, direction=data["direction"],
        status=initial, document_date=data["document_date"],
        sent_at=data.get("sent_at"), due_at=data.get("due_at"),
        responsible_user=actor, source=data.get("source", "MANUAL"),
        checksum=data.get("checksum"), description=data.get("description", ""),
        metadata=data.get("metadata", {}), needs_review=bool(matches),
    )
    for candidate, score, fields in matches:
        DuplicateCandidate.objects.create(
            document=document, candidate_document=candidate,
            score=score, matched_fields=fields,
        )
    DocumentEvent.objects.create(
        document=document, status=initial, event_code="REGISTERED",
        happened_at=timezone.now(), source=data.get("source", "MANUAL"),
        details={"actor_id": getattr(actor, "pk", None)},
    )
    write_audit(actor, "DOCUMENT_REGISTERED", document,
                duplicate_candidates=len(matches))
    return document


@transaction.atomic
def register_response(payload: dict, actor):
    request_id = payload.get("request_external_id")
    request_doc = Document.objects.select_related("court_case", "department").filter(
        external_id=request_id, direction="OUTGOING"
    ).first()
    if not request_doc:
        raise domain.ValidationError(
            "Исходный запрос не найден; ответ направлен на ручную проверку"
        )
    data = dict(payload)
    data.update({
        "direction": "INCOMING",
        "case_number": request_doc.court_case.case_number,
        "department": request_doc.department.code,
        "document_date": payload["document_date"],
    })
    data.setdefault("document_number", f"ANS-{request_doc.document_number}")
    data.setdefault("source", "PERMITTED_CONNECTOR")
    answer = register_document(
        data, actor, confirm_review=bool(payload.get("confirm_review", False))
    )
    answer.linked_document = request_doc
    answer.save(update_fields=["linked_document"])
    process_event(
        request_doc.pk, status_code="RESPONSE_RECEIVED", event_code="RESPONSE_RECEIVED",
        source=data["source"], actor=actor,
        details={"answer_document_id": str(answer.pk)},
    )
    write_audit(actor, "RESPONSE_LINKED", answer,
                request_id=str(request_doc.pk))
    return answer


@transaction.atomic
def register_document_batch(payloads, actor):
    """Atomically accept a packet from a permitted connector; rollback on error."""
    return [register_document(payload, actor) for payload in payloads]
