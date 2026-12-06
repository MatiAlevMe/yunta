-- 007 — agentes conversacionales (F02/F03/F04/F08) y aplicación gobernada de escenarios What-If (F08/F14).
-- Aditiva sobre 001–006; nunca modifica tablas centrales de cupos ni los checksums previos.

CREATE TABLE interview_sessions (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    channel TEXT NOT NULL DEFAULT 'web' CHECK (channel IN ('web', 'whatsapp', 'voice')),
    language TEXT NOT NULL DEFAULT 'es' CHECK (language IN ('es', 'ht')),
    status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'AWAITING_CONFIRMATION', 'CONFIRMED', 'CANCELLED')),
    transcript_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(transcript_json)),
    proposed_patch_json TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(proposed_patch_json)),
    missing_fields_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(missing_fields_json)),
    confirmed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX ix_interview_tenant_worker ON interview_sessions (tenant_id, worker_id, updated_at);

CREATE TABLE match_queries (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    raw_query TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'es' CHECK (language IN ('es', 'ht')),
    extracted_json TEXT NOT NULL CHECK (json_valid(extracted_json)),
    warnings_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(warnings_json)),
    ranked_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(ranked_json)),
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX ix_match_queries_tenant_created ON match_queries (tenant_id, created_at);

CREATE TABLE enrichment_plans (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    faena_id TEXT REFERENCES faenas (id),
    snapshot_hash TEXT NOT NULL,
    gaps_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(gaps_json)),
    questions_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(questions_json)),
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'ANSWERED', 'REOPTIMIZED')),
    answer_patch_json TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(answer_patch_json)),
    reoptimized_json TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(reoptimized_json)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX ix_enrichment_tenant_faena ON enrichment_plans (tenant_id, faena_id, updated_at);

CREATE TABLE scenario_applications (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    scenario_id TEXT NOT NULL REFERENCES scenarios (id),
    idempotency_key TEXT NOT NULL,
    base_snapshot_hash TEXT NOT NULL,
    post_snapshot_hash TEXT NOT NULL,
    expected_version INTEGER NOT NULL CHECK (expected_version >= 1),
    applied_changes_json TEXT NOT NULL CHECK (json_valid(applied_changes_json)),
    reoptimized_proposals_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(reoptimized_proposals_json)),
    dispatched_offer_ids_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(dispatched_offer_ids_json)),
    applied_by TEXT NOT NULL,
    applied_at TEXT NOT NULL
);
CREATE UNIQUE INDEX ux_scenario_applications_idem ON scenario_applications (tenant_id, scenario_id, idempotency_key);
CREATE INDEX ix_scenario_applications_tenant ON scenario_applications (tenant_id, applied_at);
