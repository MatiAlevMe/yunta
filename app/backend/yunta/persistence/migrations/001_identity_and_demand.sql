-- 001 — identidad y demanda (INTEGRACION_BACKEND §5).
-- Horas en ISO 8601 UTC; intervalos semiabiertos [start_at, end_at).

CREATE TABLE tenants (
    id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    country_pack TEXT NOT NULL,
    timezone TEXT NOT NULL,
    demo_mode INTEGER NOT NULL DEFAULT 1 CHECK (demo_mode IN (0, 1)),
    created_at TEXT NOT NULL
);

CREATE TABLE workers (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    alias TEXT NOT NULL,
    language TEXT NOT NULL,
    profile_version INTEGER NOT NULL CHECK (profile_version >= 1),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    opt_in INTEGER NOT NULL DEFAULT 0 CHECK (opt_in IN (0, 1)),
    skills_declared TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(skills_declared)),
    transport_preferences TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(transport_preferences)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (tenant_id, alias)
);
CREATE INDEX ix_workers_tenant_active ON workers (tenant_id, active);

CREATE TABLE worker_channels (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    provider TEXT NOT NULL,
    external_subject_ref TEXT NOT NULL,
    consent_contact_at TEXT,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    UNIQUE (tenant_id, provider, external_subject_ref)
);

CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    actor_type TEXT NOT NULL CHECK (actor_type IN ('WORKER', 'CONTRACTOR', 'SYSTEM', 'REVIEWER')),
    actor_id TEXT NOT NULL,
    role TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE worker_availability (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('AVAILABLE', 'UNAVAILABLE', 'UNKNOWN')),
    source_event_id TEXT NOT NULL,
    confirmed_at TEXT,
    CHECK (end_at > start_at)
);
CREATE INDEX ix_availability_worker ON worker_availability (worker_id, start_at, end_at);

CREATE TABLE faenas (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    contractor_id TEXT NOT NULL,
    title TEXT NOT NULL,
    location_label TEXT NOT NULL,
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL,
    timezone TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity >= 0),
    terms_version INTEGER NOT NULL CHECK (terms_version >= 1),
    version INTEGER NOT NULL CHECK (version >= 1),
    status TEXT NOT NULL CHECK (status IN ('DRAFT', 'PUBLISHED', 'CLOSED', 'CANCELLED')),
    currency TEXT NOT NULL CHECK (length(currency) = 3),
    declared_pay_minor INTEGER NOT NULL CHECK (declared_pay_minor >= 0),
    pay_unit TEXT NOT NULL CHECK (pay_unit IN ('JORNADA', 'HORA', 'TRATO')),
    required_skills TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(required_skills)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (end_at > start_at)
);
CREATE INDEX ix_faenas_tenant_status ON faenas (tenant_id, status, start_at);

CREATE TABLE faena_terms (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    faena_id TEXT NOT NULL REFERENCES faenas (id),
    terms_version INTEGER NOT NULL CHECK (terms_version >= 1),
    terms_hash TEXT NOT NULL,
    snapshot TEXT NOT NULL CHECK (json_valid(snapshot)),
    reviewed_by TEXT NOT NULL,
    published_at TEXT NOT NULL,
    UNIQUE (faena_id, terms_version)
);

CREATE TABLE transport_resources (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    mode TEXT NOT NULL,
    label TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity >= 1)
);

CREATE TABLE transport_options (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    faena_id TEXT NOT NULL REFERENCES faenas (id),
    mode TEXT NOT NULL,
    pickup_zone TEXT NOT NULL,
    departure_at TEXT NOT NULL,
    seats INTEGER NOT NULL CHECK (seats >= 1),
    resource_id TEXT REFERENCES transport_resources (id)
);
CREATE INDEX ix_transport_options_faena ON transport_options (faena_id);
CREATE INDEX ix_transport_options_resource ON transport_options (resource_id, departure_at);
