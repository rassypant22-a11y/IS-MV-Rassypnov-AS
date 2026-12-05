from django.contrib.auth.decorators import login_required, permission_required
from django.http import JsonResponse
from .services import build_summary_report


@login_required
@permission_required("documents.view_document", raise_exception=True)
def report_json(request):
    report = build_summary_report(
        request.GET.get("date_from"), request.GET.get("date_to"),
        request.GET.get("department"),
    )
    return JsonResponse(report, json_dumps_params={"ensure_ascii": False})
