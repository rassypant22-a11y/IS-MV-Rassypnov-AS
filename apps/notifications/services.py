"""Creation and de-duplication of user notifications."""
from django.db import transaction
from .models import Notification
from apps.monitoring.services import write_audit


@transaction.atomic
def create_notification(document, notification_type: str, message: str, actor=None):
    recipient = document.responsible_user or actor
    if recipient is None:
        return None
    if Notification.objects.filter(
        document=document, recipient=recipient,
        notification_type=notification_type, read_at__isnull=True,
    ).exists():
        return None
    note = Notification.objects.create(
        recipient=recipient, document=document,
        notification_type=notification_type, message=message,
    )
    write_audit(actor, "NOTIFICATION_CREATED", note,
                notification_type=notification_type)
    return note
