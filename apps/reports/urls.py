from django.urls import path
from . import views

urlpatterns = [
    path("api/reports/summary/", views.report_json, name="report_json"),
    path("reports/", views.report_page, name="report_page"),
    path("reports/export/", views.report_export, name="report_export"),
]
