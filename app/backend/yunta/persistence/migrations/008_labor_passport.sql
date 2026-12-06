-- 008 — Pasaporte Laboral Digital, trazas LLM (Mistral) y auditoría de evaluaciones F10.
-- Aditiva sobre 001–007; nunca modifica tablas previas ni sus checksums.

CREATE TABLE competency_catalog (
    code TEXT PRIMARY KEY,
    label_es TEXT NOT NULL,
    label_ht TEXT NOT NULL,
    aliases_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(aliases_json)),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL
);

INSERT INTO competency_catalog (code, label_es, label_ht, aliases_json, active, created_at) VALUES
    ('cosecha', 'Cosecha manual / frutal', 'Rekòlt fwi / agrikòl', '["cosecha","fruta","cereza","uva","manzana","arandano","rekòlt"]', 1, '2026-12-06T00:00:00+00:00'),
    ('poda', 'Poda de frutales / temporada', 'Tay pyebwa', '["poda","podar","tijera","durazno","parron","tay"]', 1, '2026-12-06T00:00:00+00:00'),
    ('raleo', 'Raleo de fruta / brotes', 'Klèsi fwi', '["raleo","ralear","desbrote","aclareo"]', 1, '2026-12-06T00:00:00+00:00'),
    ('riego', 'Riego y fertirriego', 'Wozaj / irigasyon', '["riego","goteo","fertirriego","wozaj","irigasyon"]', 1, '2026-12-06T00:00:00+00:00'),
    ('seleccion', 'Selección en línea / predio', 'Triyaj fwi', '["seleccion","calibrado","triyaj"]', 1, '2026-12-06T00:00:00+00:00'),
    ('embalaje', 'Embalaje y etiquetado', 'Anbalaj ak etikèt', '["embalaje","embalar","cajas","etiquetado"]', 1, '2026-12-06T00:00:00+00:00'),
    ('packing', 'Packing y línea de proceso', 'Anbalaj paking', '["packing","embalaje","anbalaj"]', 1, '2026-12-06T00:00:00+00:00'),
    ('bodega', 'Bodega y carga / descarga', 'Depo ak chajman', '["bodega","carga","pallet","descarga","depo"]', 1, '2026-12-06T00:00:00+00:00'),
    ('maquinaria', 'Manejo de tractor y maquinaria', 'Traktè ak machin', '["tractor","maquinaria","coloso","traktè"]', 1, '2026-12-06T00:00:00+00:00'),
    ('limpieza', 'Limpieza de terreno / predio', 'Netwayaj teren', '["limpieza","aseo","desmalezado","netwayaj"]', 1, '2026-12-06T00:00:00+00:00');

CREATE TABLE worker_passport_profiles (
    worker_id TEXT PRIMARY KEY REFERENCES workers (id),
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    zone_label TEXT NOT NULL DEFAULT '',
    availability_status TEXT NOT NULL DEFAULT 'UNKNOWN'
        CHECK (availability_status IN ('AVAILABLE', 'PARTIAL', 'UNAVAILABLE', 'UNKNOWN')),
    max_travel_minutes INTEGER CHECK (max_travel_minutes IS NULL OR max_travel_minutes >= 5),
    preferred_zones_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(preferred_zones_json)),
    preferred_shift_types_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(preferred_shift_types_json)),
    preferred_schedule_json TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(preferred_schedule_json)),
    min_pay_minor INTEGER CHECK (min_pay_minor IS NULL OR min_pay_minor >= 0),
    min_pay_unit TEXT CHECK (min_pay_unit IS NULL OR min_pay_unit IN ('JORNADA', 'HORA', 'TRATO')),
    continuity_opt_in INTEGER NOT NULL DEFAULT 0 CHECK (continuity_opt_in IN (0, 1)),
    preferred_pickup_zones_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(preferred_pickup_zones_json)),
    whatsapp_interview_opt_in INTEGER NOT NULL DEFAULT 1 CHECK (whatsapp_interview_opt_in IN (0, 1)),
    updated_at TEXT NOT NULL
);

CREATE TABLE worker_competencies (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    activity_code TEXT NOT NULL,
    crop_code TEXT,
    seasons_declared INTEGER CHECK (seasons_declared IS NULL OR seasons_declared >= 0),
    years_declared REAL CHECK (years_declared IS NULL OR years_declared >= 0),
    tasks_description TEXT NOT NULL DEFAULT '',
    evidence_ids_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(evidence_ids_json)),
    backing_status TEXT NOT NULL DEFAULT 'DECLARED'
        CHECK (backing_status IN ('DECLARED', 'OPERATIONAL_BACKED', 'DOCUMENT_BACKED', 'PENDING_REVIEW', 'DISPUTED')),
    updated_at TEXT NOT NULL
);
CREATE INDEX ix_worker_competencies_worker ON worker_competencies (tenant_id, worker_id, activity_code);

CREATE TABLE worker_availability_rules (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    rule_kind TEXT NOT NULL CHECK (rule_kind IN ('WEEKLY', 'EXACT', 'EXCEPTION_UNAVAILABLE', 'PREFERENCE')),
    weekday INTEGER CHECK (weekday IS NULL OR (weekday >= 0 AND weekday <= 6)),
    start_time TEXT,
    end_time TEXT,
    start_at TEXT,
    end_at TEXT,
    is_hard_constraint INTEGER NOT NULL DEFAULT 1 CHECK (is_hard_constraint IN (0, 1)),
    reason TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX ix_worker_avail_rules ON worker_availability_rules (tenant_id, worker_id, active);

CREATE TABLE passport_shares (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    token TEXT NOT NULL UNIQUE,
    scope_json TEXT NOT NULL CHECK (json_valid(scope_json)),
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX ix_passport_shares_worker ON passport_shares (tenant_id, worker_id, created_at);

CREATE TABLE llm_traces (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    error_code TEXT,
    cost_usd TEXT NOT NULL DEFAULT '0',
    created_at TEXT NOT NULL
);
CREATE INDEX ix_llm_traces_tenant_created ON llm_traces (tenant_id, created_at);

CREATE TABLE evaluation_audit (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    evaluation_id TEXT NOT NULL REFERENCES evaluations (id),
    action TEXT NOT NULL CHECK (action IN ('SUBMITTED', 'RECTIFIED', 'WITHDRAWN', 'APPEALED', 'RESOLVED')),
    actor_role TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX ix_evaluation_audit_eval ON evaluation_audit (tenant_id, evaluation_id, created_at);
