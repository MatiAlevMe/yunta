CREATE TABLE proof_challenges (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    issuer_id TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('CHECKIN', 'CHECKOUT')),
    issued_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    qr_hash TEXT NOT NULL,
    manual_hash TEXT NOT NULL,
    used_at TEXT,
    revoked_at TEXT,
    manual_failures INTEGER NOT NULL DEFAULT 0
);

CREATE UNIQUE INDEX ux_proof_challenge_open ON proof_challenges (assignment_id, kind)
    WHERE used_at IS NULL AND revoked_at IS NULL;
CREATE INDEX ix_proof_challenge_summary ON proof_challenges (tenant_id, assignment_id, kind, used_at);

CREATE TABLE proof_challenge_audit (
    id INTEGER PRIMARY KEY,
    challenge_id TEXT REFERENCES proof_challenges (id),
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    assignment_id TEXT NOT NULL REFERENCES assignments (id),
    worker_id TEXT NOT NULL REFERENCES workers (id),
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('ISSUED', 'REVOKED', 'VERIFIED', 'INVALID_MANUAL', 'INVALID_QR')),
    recorded_at TEXT NOT NULL
);
CREATE INDEX ix_proof_challenge_attempts ON proof_challenge_audit (tenant_id, worker_id, action, recorded_at);
