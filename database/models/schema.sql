-- Логическая/физическая схема учебного прототипа ИС-МВ (PostgreSQL)
-- Пользователи и группы создаются встроенными миграциями Django (auth_user, auth_group).
CREATE TABLE department (
  id BIGSERIAL PRIMARY KEY,
  code VARCHAR(16) NOT NULL UNIQUE,
  name VARCHAR(150) NOT NULL,
  kind VARCHAR(8) NOT NULL DEFAULT 'OTHER',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT ck_department_kind CHECK (kind IN ('MVD','FSSP','OTHER'))
);
CREATE TABLE court_case (
  id BIGSERIAL PRIMARY KEY,
  case_number VARCHAR(64) NOT NULL UNIQUE,
  category VARCHAR(12) NOT NULL,
  opened_on DATE NOT NULL,
  closed_on DATE NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT ck_court_case_category CHECK (category IN ('CIVIL','CRIMINAL','ADMIN','OTHER')),
  CONSTRAINT ck_court_case_dates CHECK (closed_on IS NULL OR closed_on >= opened_on)
);
CREATE TABLE document_type (
  id BIGSERIAL PRIMARY KEY,
  code VARCHAR(32) NOT NULL UNIQUE,
  name VARCHAR(100) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE document_status (
  id BIGSERIAL PRIMARY KEY,
  code VARCHAR(32) NOT NULL UNIQUE,
  name VARCHAR(80) NOT NULL,
  is_final BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE deadline_rule (
  id BIGSERIAL PRIMARY KEY,
  document_type_id BIGINT NOT NULL REFERENCES document_type(id) ON DELETE RESTRICT,
  department_id BIGINT NULL REFERENCES department(id) ON DELETE RESTRICT,
  duration_hours INTEGER NOT NULL DEFAULT 24,
  warning_hours INTEGER NOT NULL DEFAULT 24,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT uq_deadline_type_dept UNIQUE (document_type_id, department_id),
  CONSTRAINT ck_deadline_duration_positive CHECK (duration_hours > 0),
  CONSTRAINT ck_deadline_warning_nonnegative CHECK (warning_hours >= 0)
);
CREATE TABLE document (
  id UUID PRIMARY KEY,
  external_id VARCHAR(128) NULL,
  document_number VARCHAR(128) NOT NULL,
  document_type_id BIGINT NOT NULL REFERENCES document_type(id) ON DELETE RESTRICT,
  court_case_id BIGINT NOT NULL REFERENCES court_case(id) ON DELETE RESTRICT,
  department_id BIGINT NOT NULL REFERENCES department(id) ON DELETE RESTRICT,
  direction VARCHAR(8) NOT NULL,
  status_id BIGINT NOT NULL REFERENCES document_status(id) ON DELETE RESTRICT,
  document_date DATE NOT NULL,
  registered_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  sent_at TIMESTAMPTZ NULL,
  due_at TIMESTAMPTZ NULL,
  completed_at TIMESTAMPTZ NULL,
  responsible_user_id BIGINT NULL REFERENCES auth_user(id) ON DELETE RESTRICT,
  source VARCHAR(32) NOT NULL DEFAULT 'MANUAL',
  checksum VARCHAR(64) NULL,
  linked_document_id UUID NULL REFERENCES document(id) ON DELETE RESTRICT,
  needs_review BOOLEAN NOT NULL DEFAULT FALSE,
  description VARCHAR(500) NOT NULL DEFAULT '',
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  CONSTRAINT ck_document_direction CHECK (direction IN ('OUTGOING','INCOMING'))
);
CREATE UNIQUE INDEX uq_document_external_id ON document(external_id) WHERE external_id IS NOT NULL;
CREATE INDEX ix_doc_status_due ON document(status_id, due_at);
CREATE INDEX ix_doc_case_date ON document(court_case_id, document_date);
CREATE INDEX ix_doc_dept_reg ON document(department_id, registered_at);
CREATE INDEX ix_doc_num_date ON document(document_number, document_date);
CREATE TABLE document_event (
  id UUID PRIMARY KEY,
  document_id UUID NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  status_id BIGINT NOT NULL REFERENCES document_status(id) ON DELETE RESTRICT,
  event_code VARCHAR(64) NOT NULL,
  happened_at TIMESTAMPTZ NOT NULL,
  source VARCHAR(32) NOT NULL,
  source_event_id VARCHAR(128) NULL,
  details JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE UNIQUE INDEX uq_event_source_id ON document_event(source, source_event_id) WHERE source_event_id IS NOT NULL;
CREATE INDEX ix_event_doc_time ON document_event(document_id, happened_at);
CREATE TABLE duplicate_candidate (
  id BIGSERIAL PRIMARY KEY,
  document_id UUID NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  candidate_document_id UUID NOT NULL REFERENCES document(id) ON DELETE RESTRICT,
  score NUMERIC(5,2) NOT NULL,
  matched_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
  review_status VARCHAR(12) NOT NULL DEFAULT 'PENDING',
  reviewed_by_id BIGINT NULL REFERENCES auth_user(id) ON DELETE RESTRICT,
  reviewed_at TIMESTAMPTZ NULL,
  CONSTRAINT uq_duplicate_pair UNIQUE (document_id, candidate_document_id),
  CONSTRAINT ck_duplicate_score_range CHECK (score >= 0 AND score <= 100),
  CONSTRAINT ck_duplicate_documents_different CHECK (document_id <> candidate_document_id),
  CONSTRAINT ck_duplicate_review_status CHECK (review_status IN ('PENDING','CONFIRMED','REJECTED'))
);
CREATE TABLE notification (
  id BIGSERIAL PRIMARY KEY,
  recipient_id BIGINT NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
  document_id UUID NULL REFERENCES document(id) ON DELETE CASCADE,
  notification_type VARCHAR(32) NOT NULL,
  message TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  read_at TIMESTAMPTZ NULL
);
CREATE INDEX ix_note_user_read ON notification(recipient_id, read_at);
CREATE TABLE audit_log (
  id BIGSERIAL PRIMARY KEY,
  actor_id BIGINT NULL REFERENCES auth_user(id) ON DELETE RESTRICT,
  action VARCHAR(64) NOT NULL,
  object_type VARCHAR(64) NOT NULL,
  object_id VARCHAR(64) NOT NULL,
  result VARCHAR(16) NOT NULL DEFAULT 'SUCCESS',
  occurred_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  details JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX ix_audit_object ON audit_log(object_type, object_id);
CREATE INDEX ix_audit_time ON audit_log(occurred_at);
