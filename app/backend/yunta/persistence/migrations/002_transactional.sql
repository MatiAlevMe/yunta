-- 002 — transaccional (INTEGRACION_BACKEND §5).
-- La oferta no reserva cupo (ADR 0003 D1). `RESERVADA` no existe.

CREATE TABLE assignments (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    faena_id TEXT NOT NULL REFERENCES faenas (id),
    state TEXT NOT NULL CHECK (state IN (
        'OFERTA_ENVIADA', 'EN_ESPERA', 'CONFIRMADA', 'RECHAZADA', 'EXPIRADA',
        'CANCELADA', 'BLOQUEADA', 'ASISTIO', 'NO_ASISTIO'
    )),
    reason_code TEXT,
    version INTEGER NOT NULL CHECK (version >= 1),
    confirmed_at TEXT,
    acceptance_receipt_id TEXT,
    transport_option_id TEXT REFERENCES transport_options (id),
    replaced_assignment_id TEXT REFERENCES assignments (id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX ix_assignments_faena_state ON assignments (faena_id, state);
CREATE INDEX ix_assignments_worker_state ON assignments (worker_id, state);
CREATE UNIQUE INDEX ux_assignments_active_pair
    ON assignments (worker_id, faena_id)
    WHERE state IN ('OFERTA_ENVIADA', 'EN_ESPERA', 'CONFIRMADA');
CREATE UNIQUE INDEX ux_assignments_receipt
    ON assignments (acceptance_receipt_id)
    WHERE acceptance_receipt_id IS NOT NULL;

CREATE TABLE offers (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    terms_version INTEGER NOT NULL CHECK (terms_version >= 1),
    vacancy_id TEXT,
    prepared_at TEXT NOT NULL,
    sent_at TEXT,
    expires_at TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN (
        'PREPARED', 'SENT', 'ACCEPTED', 'DECLINED', 'EXPIRED', 'SUPERSEDED'
    )),
    explicit_response_ref TEXT,
    CHECK (expires_at > prepared_at)
);
CREATE INDEX ix_offers_assignment ON offers (assignment_id, state);
-- I4: una sola oferta activa por vacante de recuperación.
CREATE UNIQUE INDEX ux_offers_active_vacancy
    ON offers (vacancy_id)
    WHERE vacancy_id IS NOT NULL AND state IN ('PREPARED', 'SENT');

CREATE TABLE acceptance_receipts (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    offer_id TEXT NOT NULL REFERENCES offers (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    terms_version INTEGER NOT NULL CHECK (terms_version >= 1),
    terms_hash TEXT NOT NULL,
    response_event_id TEXT NOT NULL,
    received_at TEXT NOT NULL,
    accepted_at TEXT NOT NULL,
    UNIQUE (assignment_id),
    UNIQUE (offer_id)
);

CREATE TABLE waitlist (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    faena_id TEXT NOT NULL REFERENCES faenas (id),
    first_yes_received_at TEXT,
    state TEXT NOT NULL CHECK (state IN ('EN_ESPERA', 'OFRECIDA', 'CONFIRMADA', 'RETIRADA', 'EXPIRADA')),
    tie_break_id TEXT NOT NULL,
    current_offer_id TEXT REFERENCES offers (id),
    UNIQUE (worker_id, faena_id)
);
CREATE INDEX ix_waitlist_faena_fifo ON waitlist (faena_id, first_yes_received_at, tie_break_id);

CREATE TABLE vacancies (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    faena_id TEXT NOT NULL REFERENCES faenas (id),
    cancelled_assignment_id TEXT NOT NULL REFERENCES assignments (id),
    opened_at TEXT NOT NULL,
    cutoff_at TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('OPEN', 'OFFERED', 'FILLED', 'UNFILLED', 'CLOSED')),
    recovered_assignment_id TEXT REFERENCES assignments (id),
    reason TEXT NOT NULL,
    UNIQUE (cancelled_assignment_id),
    CHECK (cutoff_at >= opened_at)
);
CREATE INDEX ix_vacancies_faena_state ON vacancies (faena_id, state);

CREATE TABLE recovery_attempts (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    vacancy_id TEXT NOT NULL REFERENCES vacancies (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    attempt_no INTEGER NOT NULL CHECK (attempt_no >= 1),
    assignment_id TEXT REFERENCES assignments (id),
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('PENDING', 'ACCEPTED', 'DECLINED', 'EXPIRED', 'CLOSED')),
    reason TEXT,
    UNIQUE (vacancy_id, attempt_no)
);

CREATE TABLE arrivals (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    local_id TEXT NOT NULL,
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    actor_id TEXT NOT NULL,
    client_occurred_at TEXT NOT NULL,
    server_recorded_at TEXT NOT NULL,
    demo_run_id TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    UNIQUE (local_id),
    UNIQUE (assignment_id)
);
CREATE INDEX ix_arrivals_tenant_demo ON arrivals (tenant_id, demo_run_id);
