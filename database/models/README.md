# Модели базы данных ИС-МВ

- `logical_model.dot` / `logical_model.png` — логическая ER-модель предметных сущностей.
- `physical_model.dot` / `physical_model.png` — физическая модель PostgreSQL с десятью таблицами ИС-МВ, служебной `auth_user` и полным набором внешних ключей.
- `physical_model_compact.dot` / `.png` — компактный вариант той же физической модели.
- `schema.sql` — DDL PostgreSQL, согласованный с ограничениями Django ORM.
- `queries.sql` — запросы реестра, истории, просроченных операций и аналитики.

Таблица `auth_user` создается стандартными миграциями Django и не относится к десяти предметным таблицам ИС-МВ. Миграции предметных приложений формируются командой `python manage.py makemigrations documents monitoring notifications`, затем применяются `python manage.py migrate`.
