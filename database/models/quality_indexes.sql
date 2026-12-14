-- Индексы для новых фильтров реестра документов.

CREATE INDEX IF NOT EXISTS ix_document_document_date
    ON document (document_date);

CREATE INDEX IF NOT EXISTS ix_document_court_case_id
    ON document (court_case_id);

CREATE INDEX IF NOT EXISTS ix_document_status_department
    ON document (status_id, department_id);

-- Для поиска по case_number через FK применим индекс на court_case.case_number.
