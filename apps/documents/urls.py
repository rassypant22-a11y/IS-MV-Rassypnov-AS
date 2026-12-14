from django.urls import path
from . import views

urlpatterns = [
    path("documents/", views.document_list, name="document_list"),
    path("documents/new/", views.document_create, name="document_create"),
    path("documents/<uuid:pk>/", views.document_detail, name="document_detail"),
]
