"""Permission helpers shared by the IS-MV web modules."""
from functools import wraps
from django.contrib.auth.decorators import login_required, permission_required


def court_document_permission(permission: str):
    """Apply authentication and a permission in the documents app namespace."""
    return lambda view: login_required(permission_required(f"documents.{permission}", raise_exception=True)(view))
