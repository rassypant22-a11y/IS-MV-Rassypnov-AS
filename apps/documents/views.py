from django.contrib import messages
from django.db import IntegrityError
from django.core.paginator import Paginator
from .query_filters import InvalidDocumentFilter, apply_document_filters
from .domain import ValidationError
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from apps.monitoring.services import process_event, check_deadlines
from .forms import DocumentForm
from .models import Document, Department, CourtCase, DocumentStatus, DocumentType
from .services import register_document, DuplicateReviewRequired


@login_required
@permission_required("documents.view_document", raise_exception=True)
def document_list(request):
    qs = Document.objects.select_related("status", "department", "court_case", "document_type")
    try:
        qs = apply_document_filters(qs, request.GET)
    except InvalidDocumentFilter as exc:
        messages.error(request, str(exc))
        qs = qs.none()
    page = Paginator(qs.order_by("-document_date", "-registered_at", "pk"), 50).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(request, "monitoring/document_list.html", {
        "documents": page, "page_obj": page, "query": query.urlencode(),
        "departments": Department.objects.filter(is_active=True).order_by("name"),
        "statuses": DocumentStatus.objects.all().order_by("id"),
    })


@login_required
@permission_required("documents.view_document", raise_exception=True)
def document_detail(request, pk):
    doc = get_object_or_404(
        Document.objects.select_related("status", "department", "court_case", "document_type"),
        pk=pk,
    )
    return render(request, "monitoring/document_detail.html", {
        "doc": doc, "events": doc.events.select_related("status"),
        "statuses": DocumentStatus.objects.all(),
    })


@login_required
@permission_required("documents.add_document", raise_exception=True)
def document_create(request):
    if request.method == "POST":
        form = DocumentForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            payload = {
                "external_id": data.get("external_id"),
                "document_number": data["document_number"],
                "document_type": data["document_type_code"],
                "case_number": data["case_number"],
                "department": data["department_code"],
                "direction": data["direction"],
                "document_date": data["document_date"],
                "source": data["source"],
                "due_at": data.get("due_at"),
                "description": data["description"],
            }
            try:
                obj = register_document(payload, request.user)
                messages.success(request, "Документ зарегистрирован")
                return redirect("document_detail", pk=obj.pk)
            except DuplicateReviewRequired as exc:
                messages.warning(
                    request,
                    f"Найдены потенциальные совпадения: {len(exc.candidates)}. "
                    "Требуется проверка сотрудника; автослияние не выполняется.",
                )
            except (ValidationError, IntegrityError, CourtCase.DoesNotExist,
                    DocumentType.DoesNotExist, Department.DoesNotExist, DocumentStatus.DoesNotExist):
                messages.error(request, "Регистрация отклонена. Проверьте реквизиты; сохранённые данные не изменены.")
    else:
        form = DocumentForm()
    return render(request, "monitoring/document_form.html", {"form": form})


@login_required
@permission_required("documents.change_document", raise_exception=True)
@require_POST
def document_event(request, pk):
    get_object_or_404(Document, pk=pk)
    code = request.POST.get("status", "")
    try:
        process_event(pk, status_code=code, event_code={"ERROR": "TECHNICAL_ERROR"}.get(code, code), source="MANUAL", actor=request.user)
        messages.success(request, "Событие зарегистрировано")
    except (ValidationError, DocumentStatus.DoesNotExist):
        messages.error(request, "Недопустимое событие или переход статуса.")
    return redirect("document_detail", pk=pk)


@login_required
@permission_required("documents.change_document", raise_exception=True)
@require_POST
def deadline_check(request):
    result = check_deadlines()
    messages.success(request, f"Контроль сроков: предупреждений {result['warning']}; просрочек {result['overdue']}")
    return redirect("dashboard")
