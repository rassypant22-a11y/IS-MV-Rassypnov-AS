# IS-MV-Rassypnov-AS

Информационная система мониторинга и сопровождения
электронного межведомственного взаимодействия
районного суда с органами МВД России и ФССП России.

## Назначение

Система предназначена для учета электронных документов,
контроля их статусов, сроков обработки и формирования
аналитической отчетности.

## Технологии

- Python
- Django
- PostgreSQL
- Git

# Структура проекта

```text
IS-MV-Rassypnov-AS/
├── README.md
├── .gitignore
├── requirements.txt
├── config/
│   └── settings/
├── apps/
│   ├── documents/
│   ├── monitoring/
│   ├── notifications/
│   ├── reports/
│   └── accounts/
├── database/
│   └── models/
├── docs/
│   ├── architecture.md
│   ├── requirements.md
│   └── diagrams/
├── templates/
└── tests/                  
```

## Основные модули

- `apps/documents/` — справочники и документы, проверка входной информации, регистрация, выявление дубликатов и привязка ответов;
- `apps/monitoring/` — обработка событий, переходы статусов, контроль сроков и аудит;
- `apps/notifications/` — уведомления для ответственных сотрудников;
- `apps/reports/` — сводные отчеты и JSON-endpoint;
- `apps/accounts/` — маршруты входа/выхода и вспомогательные проверки доступа;
- `config/settings/` — настройки Django;
- `database/models/` — SQL-схема, запросы и файлы моделей;
- `docs/` — архитектура, требования и диаграммы;
