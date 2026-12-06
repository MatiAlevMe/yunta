-- 010 — Versionado auditable del Pasaporte Laboral y trazabilidad de inferencias LLM.
-- Aditiva sobre 001–008: no modifica tablas previas salvo columnas nuevas con valor por defecto.
-- La versión 009 queda reservada a otro slug; el migrador tolera huecos en la numeración.

-- Historial append-only: una fila por cambio lógico del Pasaporte (una confirmación de entrevista
-- es una sola revisión aunque toque varias tablas). `changes_json` conserva el antes y el después.
CREATE TABLE passport_revisions (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    profile_version INTEGER NOT NULL CHECK (profile_version >= 1),
    action TEXT NOT NULL CHECK (action IN (
        'PROFILE_UPDATED', 'COMPETENCY_UPSERTED', 'COMPETENCY_REMOVED', 'COMPETENCY_REVIEWED',
        'EVIDENCE_LINKED', 'EVIDENCE_UNLINKED', 'AVAILABILITY_ADDED', 'AVAILABILITY_REMOVED',
        'INTERVIEW_CONFIRMED', 'ENRICHMENT_CONFIRMED'
    )),
    source TEXT NOT NULL CHECK (source IN ('MANUAL', 'LLM_INTERVIEW', 'LLM_ENRICHMENT', 'REVIEW')),
    actor_type TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    changes_json TEXT NOT NULL CHECK (json_valid(changes_json)),
    llm_trace_ids_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(llm_trace_ids_json)),
    interview_session_id TEXT,
    enrichment_plan_id TEXT,
    reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX ix_passport_revisions_worker ON passport_revisions (tenant_id, worker_id, profile_version);

CREATE TRIGGER passport_revisions_no_update BEFORE UPDATE ON passport_revisions
BEGIN
    SELECT RAISE(ABORT, 'passport_revisions es append-only');
END;

CREATE TRIGGER passport_revisions_no_delete BEFORE DELETE ON passport_revisions
BEGIN
    SELECT RAISE(ABORT, 'passport_revisions es append-only');
END;

-- Trazabilidad de cada llamada al proveedor: hashes (sin contenido personal) y a quién sirvió.
ALTER TABLE llm_traces ADD COLUMN prompt_sha256 TEXT;
ALTER TABLE llm_traces ADD COLUMN response_sha256 TEXT;
ALTER TABLE llm_traces ADD COLUMN actor_id TEXT;
ALTER TABLE llm_traces ADD COLUMN subject_id TEXT;

-- Entrevista: versión del pasaporte sobre la que se calculó la propuesta y trazas de todos los turnos.
ALTER TABLE interview_sessions ADD COLUMN base_profile_version INTEGER;
ALTER TABLE interview_sessions ADD COLUMN llm_trace_ids_json TEXT NOT NULL DEFAULT '[]';

-- Enlaces compartidos: auditoría mínima de accesos.
ALTER TABLE passport_shares ADD COLUMN access_count INTEGER NOT NULL DEFAULT 0;
ALTER TABLE passport_shares ADD COLUMN last_accessed_at TEXT;
