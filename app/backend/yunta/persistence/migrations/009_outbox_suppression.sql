-- 009 — Supresión auditable de mensajes cuya autorización expiró o fue retirada.
-- Aditiva: conserva outbox y eventos existentes; no cambia estados ni reescribe migraciones previas.

CREATE TABLE outbox_suppressions (
    outbox_id TEXT PRIMARY KEY REFERENCES outbox (id),
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    reason TEXT NOT NULL CHECK (reason IN (
        'ASSIGNMENT_NOT_FOUND', 'ASSIGNMENT_NOT_ACTIVE', 'FAENA_NOT_PUBLISHED',
        'OFFER_NOT_ACTIVE', 'OFFER_EXPIRED', 'TERMS_CHANGED', 'CONTACT_NOT_ALLOWED', 'TENANT_MISMATCH'
    )),
    recorded_at TEXT NOT NULL
);
CREATE INDEX ix_outbox_suppressions_tenant ON outbox_suppressions (tenant_id, recorded_at);
