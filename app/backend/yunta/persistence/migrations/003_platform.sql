-- 003 — plataforma: eventos, inbox/outbox, idempotencia y demo (INTEGRACION_BACKEND §5).

CREATE TABLE operational_events (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    type TEXT NOT NULL,
    schema_version INTEGER NOT NULL DEFAULT 1 CHECK (schema_version >= 1),
    aggregate_id TEXT NOT NULL,
    aggregate_version INTEGER NOT NULL CHECK (aggregate_version >= 1),
    actor_type TEXT NOT NULL CHECK (actor_type IN ('WORKER', 'CONTRACTOR', 'SYSTEM', 'REVIEWER')),
    actor_id TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    correlation_id TEXT NOT NULL,
    causation_id TEXT,
    provenance TEXT NOT NULL CHECK (provenance IN ('synthetic', 'live', 'cached', 'declared')),
    demo_run_id TEXT,
    data_minimal TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(data_minimal))
);
CREATE INDEX ix_events_aggregate ON operational_events (tenant_id, aggregate_id, aggregate_version);
CREATE INDEX ix_events_type_time ON operational_events (tenant_id, type, occurred_at);

CREATE TABLE provider_inbox (
    id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    provider_event_id TEXT NOT NULL,
    tenant_id TEXT REFERENCES tenants (id),
    received_at TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    processed_at TEXT,
    -- I6: el ID del proveedor es idempotente por cuenta; no reprocesar un webhook.
    UNIQUE (provider, provider_event_id)
);

CREATE TABLE outbox (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    event_id TEXT NOT NULL REFERENCES operational_events (id),
    recipient_ref TEXT NOT NULL,
    template_code TEXT NOT NULL,
    payload_minimal TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(payload_minimal)),
    dedupe_key TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('PENDING', 'SENT', 'FAILED', 'UNKNOWN')),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    next_retry_at TEXT,
    provider_message_id TEXT,
    created_at TEXT NOT NULL,
    UNIQUE (dedupe_key)
);
CREATE INDEX ix_outbox_pending ON outbox (state, next_retry_at);

CREATE TABLE idempotency_keys (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    actor_id TEXT NOT NULL,
    command TEXT NOT NULL,
    key TEXT NOT NULL,
    epoch TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    result_json TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(result_json)),
    created_at TEXT NOT NULL,
    UNIQUE (tenant_id, actor_id, command, key, epoch)
);

CREATE TABLE processed_events (
    event_id TEXT PRIMARY KEY,
    processed_at TEXT NOT NULL
);

CREATE TABLE demo_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    demo_run_id TEXT NOT NULL,
    reset_epoch TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
