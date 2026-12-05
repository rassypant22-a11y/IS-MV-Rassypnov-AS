# Связь артефактов ЛР № 5 с требованиями ЛР № 2 и функциями ЛР № 3

| Источник | Элемент | Реализация|
|---|---|---|
| ЛР2, входная информация | Идентификаторы, реквизиты, ведомства, статус, источник | `Document`, справочники, `validate_document_payload()` |
| ЛР2, ИО | PK/FK, уникальность, история, отсутствие лишнего дублирования | PostgreSQL, модели `Document`, `DocumentEvent`, ограничения и индексы |
| ЛР2, МО | Контроль срока, поиск повторов, статистика | `deadline_state`, `duplicate_score`, `average_processing_hours`, `overdue_percent` |
| ЛР2, выходная информация | Реестр, карточка, проблемы, уведомления, сводка, журнал | шаблоны, `Notification`, `AuditLog`, `build_summary_report()` |
| ЛР3, функции 1–3 | Получение, проверка, регистрация | `receive_information`, `validate_document_payload`, `register_document` |
| ЛР3, функции 4–6 | Дубли, события, статусы | `find_duplicate_candidates`, `process_event`, `update_status` |
| ЛР3, функции 7–9 | Сроки, уведомления, ответы | `check_deadlines`, `create_notification`, `register_response` |
| ЛР3, функции 10–12 | Отчеты, аудит, администрирование | `build_summary_report`, `write_audit`, Django Admin / auth |

