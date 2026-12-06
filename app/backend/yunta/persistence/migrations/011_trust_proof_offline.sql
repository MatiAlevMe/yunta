-- 011 — etapa de confianza, Proof, evaluación bilateral y sincronización offline (ADR 0009).
-- Aditiva sobre 001–010: agrega columnas y tablas sin reescribir migraciones aplicadas ni
-- tocar la autoridad de cupos. Todas las filas nacen sin datos personales reales.

-- Historial inmutable de evidencia: alcance y responsable explícitos por versión.
ALTER TABLE evidence_records ADD COLUMN scope TEXT NOT NULL DEFAULT '';
ALTER TABLE evidence_records ADD COLUMN responsible_ref TEXT;
ALTER TABLE evidence_records ADD COLUMN revoked_at TEXT;
CREATE INDEX ix_evidence_subject_kind ON evidence_records (tenant_id, subject_type, subject_id, kind, version);

-- Alertas de vencimiento deduplicadas por evidencia/umbral/versión.
CREATE TABLE evidence_alerts (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    evidence_id TEXT NOT NULL,
    evidence_version INTEGER NOT NULL CHECK (evidence_version >= 1),
    days_threshold INTEGER NOT NULL CHECK (days_threshold IN (7, 14, 30)),
    valid_until TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (tenant_id, evidence_id, evidence_version, days_threshold)
);
CREATE INDEX ix_evidence_alerts_tenant ON evidence_alerts (tenant_id, created_at);

-- Código opaco de llegada: se guarda solo su hash y un prefijo; nunca el token crudo.
CREATE TABLE proof_codes (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    code_hash TEXT NOT NULL,
    code_prefix TEXT NOT NULL,
    issued_to TEXT NOT NULL,
    issued_by TEXT NOT NULL,
    issued_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    redeemed_at TEXT,
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    revoked_at TEXT,
    UNIQUE (tenant_id, assignment_id, code_hash)
);
CREATE INDEX ix_proof_codes_assignment ON proof_codes (tenant_id, assignment_id, expires_at);

-- Huella del payload por evento: reutilizar client_event_id con otro payload es conflicto.
ALTER TABLE proof_events ADD COLUMN payload_hash TEXT;
ALTER TABLE proof_events ADD COLUMN actor_id TEXT;
ALTER TABLE proof_events ADD COLUMN code_id TEXT REFERENCES proof_codes (id);

-- Sesión y dispositivo que capturaron un evento offline; el servidor conserva la autoridad.
CREATE TABLE offline_sync_events (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    client_event_id TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK (event_type IN ('CHECKIN', 'CHECKOUT')),
    actor_id TEXT NOT NULL,
    actor_role TEXT NOT NULL CHECK (actor_role IN ('WORKER', 'CONTRACTOR', 'SYSTEM', 'REVIEWER')),
    payload_hash TEXT NOT NULL,
    occurred_at_device TEXT NOT NULL,
    recorded_at_server TEXT NOT NULL,
    device_timezone TEXT,
    demo_run_id TEXT,
    status TEXT NOT NULL CHECK (status IN ('SYNCED', 'CONFLICT', 'FAILED')),
    proof_event_id TEXT,
    server_version INTEGER,
    message TEXT NOT NULL DEFAULT '',
    UNIQUE (tenant_id, client_event_id)
);
CREATE INDEX ix_offline_sync_assignment ON offline_sync_events (tenant_id, assignment_id, event_type, recorded_at_server);

-- Propuestas estructuradas del agente para evaluación: se persisten solo al confirmar el actor.
ALTER TABLE evaluations ADD COLUMN source_proposal_id TEXT;
ALTER TABLE evaluations ADD COLUMN agent_trace_id TEXT;

-- Métricas verificadas de Proof y evaluación por fecha operativa (proyección reproducible).
CREATE TABLE proof_metrics_snapshots (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    as_of TEXT NOT NULL,
    metric_json TEXT NOT NULL CHECK (json_valid(metric_json)),
    created_at TEXT NOT NULL
);
CREATE INDEX ix_proof_metrics_tenant ON proof_metrics_snapshots (tenant_id, as_of);
