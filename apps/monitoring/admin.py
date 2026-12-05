from django.contrib import admin
from .models import AuditLog, DocumentEvent

admin.site.register([DocumentEvent, AuditLog])
