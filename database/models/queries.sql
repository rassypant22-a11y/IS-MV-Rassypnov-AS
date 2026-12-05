-- Сводка по статусам за период (параметры :date_from и :date_to задаются клиентом)
SELECT ds.name AS status, COUNT(*) AS documents_count
FROM document d
JOIN document_status ds ON ds.id = d.status_id
WHERE d.registered_at::date BETWEEN :date_from AND :date_to
GROUP BY ds.name
ORDER BY documents_count DESC;

-- Проблемные операции: срок истек, документ еще не завершен
SELECT d.id, d.document_number, dep.name AS department, d.due_at, ds.name AS status
FROM document d
JOIN department dep ON dep.id = d.department_id
JOIN document_status ds ON ds.id = d.status_id
WHERE d.due_at < CURRENT_TIMESTAMP AND ds.is_final = FALSE
ORDER BY d.due_at;

-- История статусов отдельного документа
SELECT e.happened_at, e.event_code, s.name AS status, e.source
FROM document_event e
JOIN document_status s ON s.id = e.status_id
WHERE e.document_id = :document_id
ORDER BY e.happened_at, e.id;

-- Количество документов по ведомствам и статусам
SELECT dep.name AS department, st.name AS status, COUNT(*) AS total
FROM document d
JOIN department dep ON dep.id = d.department_id
JOIN document_status st ON st.id = d.status_id
GROUP BY dep.name, st.name
ORDER BY dep.name, st.name;
