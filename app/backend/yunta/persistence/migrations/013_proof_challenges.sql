-- Los códigos de la etapa de confianza conservan event_kind NULL y su contrato previo.
ALTER TABLE proof_codes ADD COLUMN event_kind TEXT CHECK (event_kind IN ('CHECKIN', 'CHECKOUT'));
ALTER TABLE proof_codes ADD COLUMN manual_hash TEXT;
ALTER TABLE proof_codes ADD COLUMN manual_failures INTEGER NOT NULL DEFAULT 0 CHECK (manual_failures >= 0);

CREATE UNIQUE INDEX ux_proof_challenge_open ON proof_codes (assignment_id, event_kind)
    WHERE event_kind IS NOT NULL AND redeemed_at IS NULL AND revoked_at IS NULL;
CREATE INDEX ix_proof_challenge_summary ON proof_codes (tenant_id, assignment_id, event_kind, redeemed_at);

CREATE TABLE proof_challenge_audit (
    id INTEGER PRIMARY KEY,
    challenge_id TEXT NOT NULL REFERENCES proof_codes (id),
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('ISSUED', 'REVOKED', 'VERIFIED', 'INVALID_MANUAL', 'INVALID_QR')),
    recorded_at TEXT NOT NULL
);
CREATE INDEX ix_proof_challenge_attempts ON proof_challenge_audit (tenant_id, worker_id, action, recorded_at);
