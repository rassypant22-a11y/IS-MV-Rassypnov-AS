from django.urls import path
from . import views

urlpatterns = [
    path("documents/", views.document_list, name="document_list"),
    path("documents/new/", views.document_create, name="document_create"),
    path("documents/deadlines/check/", views.deadline_check, name="deadline_check"),
    path("documents/<uuid:pk>/event/", views.document_event, name="document_event"),
    path("documents/<uuid:pk>/", views.document_detail, name="document_detail"),
]
