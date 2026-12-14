from django.core.management.base import BaseCommand
from apps.documents.models import Department, DocumentStatus, DocumentType

class Command(BaseCommand):
    help = "Создает минимальные справочники ИС-МВ для учебного запуска"

    def handle(self, *args, **options):
        departments = [
            ("MVD", "МВД России (территориальное подразделение)", "MVD"),
            ("FSSP", "ФССП России (территориальное подразделение)", "FSSP"),
        ]
        for code, name, kind in departments:
            Department.objects.update_or_create(code=code, defaults={"name":name,"kind":kind,"is_active":True})
        types = [("REQUEST", "Межведомственный запрос"), ("RESPONSE", "Ответ ведомства"), ("EXECUTIVE", "Исполнительный документ")]
        for code, name in types:
            DocumentType.objects.update_or_create(code=code, defaults={"name":name,"is_active":True})
        statuses = [
            ("REGISTERED", "Зарегистрирован", False), ("NEEDS_REVIEW", "Требует проверки", False),
            ("SENT", "Отправлен", False), ("DELIVERED", "Доставлен", False),
            ("RESPONSE_RECEIVED", "Получен ответ", False), ("OVERDUE", "Просрочен", False),
            ("ERROR", "Ошибка", False), ("CLOSED", "Завершен", True),
        ]
        for code, name, final in statuses:
            DocumentStatus.objects.update_or_create(code=code, defaults={"name":name,"is_final":final})
        self.stdout.write(self.style.SUCCESS("Справочники ИС-МВ созданы или обновлены"))
