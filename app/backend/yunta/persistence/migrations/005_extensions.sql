-- 005 — extensiones integradas: evidencia (F09), Proof (F13), evaluación (F10) y escenarios (F08/F14).
-- Aditiva sobre 001–004; nunca modifica tablas centrales de cupos ni los checksums previos.

CREATE TABLE evidence_records (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    subject_type TEXT NOT NULL CHECK (subject_type IN ('WORKER', 'CONTRACTOR', 'FAENA')),
    subject_id TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('DECLARATION', 'DOCUMENT_REVIEW', 'NORMATIVE_REFERENCE', 'AUTHORIZED_REGISTRY')),
    status TEXT NOT NULL CHECK (status IN ('PENDIENTE', 'EVIDENCIA_REVISADA', 'REQUIERE_ACLARACION', 'NO_VERIFICABLE')),
    source_json TEXT NOT NULL CHECK (json_valid(source_json)),
    purpose TEXT NOT NULL,
    summary TEXT NOT NULL,
    reviewed_at TEXT,
    valid_from TEXT,
    valid_until TEXT,
    reviewer_ref TEXT,
    limitations_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(limitations_json)),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    supersedes_id TEXT REFERENCES evidence_records (id),
    created_at TEXT NOT NULL
);
CREATE INDEX ix_evidence_tenant_subject ON evidence_records (tenant_id, subject_type, subject_id, version);

CREATE TABLE proof_summaries (
    assignment_id TEXT PRIMARY KEY REFERENCES assignments (id),
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT REFERENCES workers (id),
    contractor_id TEXT,
    faena_id TEXT REFERENCES faenas (id),
    status TEXT NOT NULL CHECK (status IN (
        'PENDING_CHECKIN', 'CHECKIN_PENDING_SYNC', 'ARRIVED', 'AWAITING_ACK',
        'VERIFIED_BILATERAL', 'DISPUTED', 'CLOSED_UNVERIFIED'
    )),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    summary_version INTEGER NOT NULL DEFAULT 1 CHECK (summary_version >= 1),
    checkin_at TEXT,
    checkout_at TEXT,
    worker_ack INTEGER NOT NULL DEFAULT 0 CHECK (worker_ack IN (0, 1)),
    contractor_ack INTEGER NOT NULL DEFAULT 0 CHECK (contractor_ack IN (0, 1)),
    dispute_reason TEXT,
    provenance TEXT NOT NULL DEFAULT 'SYNTHETIC' CHECK (provenance IN ('SYNTHETIC', 'LIVE', 'CACHED', 'DECLARED')),
    updated_at TEXT NOT NULL
);
CREATE INDEX ix_proof_tenant_status ON proof_summaries (tenant_id, status);

CREATE TABLE proof_events (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    actor TEXT NOT NULL CHECK (actor IN ('WORKER', 'CONTRACTOR')),
    kind TEXT NOT NULL CHECK (kind IN ('CHECKIN', 'CHECKOUT', 'WORKER_ACK', 'CONTRACTOR_ACK', 'DISPUTE')),
    occurred_at TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    summary_version INTEGER CHECK (summary_version IS NULL OR summary_version >= 1),
    client_event_id TEXT,
    reason TEXT,
    provenance TEXT NOT NULL DEFAULT 'SYNTHETIC' CHECK (provenance IN ('SYNTHETIC', 'LIVE', 'CACHED', 'DECLARED'))
);
CREATE INDEX ix_proof_events_assignment ON proof_events (tenant_id, assignment_id, recorded_at);
CREATE UNIQUE INDEX ux_proof_events_client
    ON proof_events (tenant_id, client_event_id)
    WHERE client_event_id IS NOT NULL;

CREATE TABLE evaluations (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    direction TEXT NOT NULL CHECK (direction IN ('WORKER_TO_CONTRACTOR', 'CONTRACTOR_TO_WORKER')),
    subject_id TEXT,
    answers_json TEXT NOT NULL CHECK (json_valid(answers_json)),
    submitted_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'SUBMITTED' CHECK (status IN ('SUBMITTED', 'UNDER_REVIEW', 'CORRECTED', 'WITHDRAWN')),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    provenance TEXT NOT NULL DEFAULT 'SYNTHETIC' CHECK (provenance IN ('SYNTHETIC', 'LIVE', 'CACHED', 'DECLARED')),
    disputed INTEGER NOT NULL DEFAULT 0 CHECK (disputed IN (0, 1))
);
CREATE INDEX ix_evaluations_tenant_subject ON evaluations (tenant_id, subject_id, assignment_id, version);

CREATE TABLE scenarios (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    base_snapshot_hash TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('OPTIMAL', 'FEASIBLE', 'UNRESOLVED', 'INVALID')),
    request_json TEXT NOT NULL CHECK (json_valid(request_json)),
    result_json TEXT NOT NULL CHECK (json_valid(result_json)),
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX ix_scenarios_tenant_created ON scenarios (tenant_id, created_at);
