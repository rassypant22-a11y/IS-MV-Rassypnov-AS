from django.core.management.base import BaseCommand
from apps.monitoring.services import check_deadlines

class Command(BaseCommand):
    help = "Проверяет сроки сопровождения документов и создает уведомления"
    def handle(self, *args, **options):
        result = check_deadlines()
        self.stdout.write(self.style.SUCCESS(
            f"Проверка завершена. Предупреждений: {result['warning']}; просрочек: {result['overdue']}"))
