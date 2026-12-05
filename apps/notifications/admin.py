from django.contrib import admin
from .models import Notification

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "notification_type", "document", "created_at", "read_at")
    list_filter = ("notification_type", "created_at", "read_at")
    search_fields = ("recipient__username", "message", "document__document_number")
