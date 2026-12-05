from django.urls import path
from . import views

urlpatterns = [path("api/reports/summary/", views.report_json, name="report_json")]
