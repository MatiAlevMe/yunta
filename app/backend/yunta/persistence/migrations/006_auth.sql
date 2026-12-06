-- 006 — autenticación demo (ADR 0006).
-- Usuarios con hash scrypt y sesiones opacas en la misma base SQLite.
-- Las columnas nuevas de `sessions` son nullable para conservar filas D16 existentes.

CREATE TABLE users (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL REFERENCES tenants (id),
    username TEXT NOT NULL,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('WORKER', 'CONTRACTOR', 'SYSTEM', 'REVIEWER')),
    actor_id TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (tenant_id, username),
    CHECK (length(username) BETWEEN 1 AND 64),
    CHECK (length(password_hash) BETWEEN 1 AND 512)
);
CREATE INDEX ix_users_tenant_username ON users (tenant_id, username);
CREATE INDEX ix_users_tenant_role ON users (tenant_id, role);

ALTER TABLE sessions ADD COLUMN user_id TEXT;
ALTER TABLE sessions ADD COLUMN token_hash TEXT;
ALTER TABLE sessions ADD COLUMN revoked_at TEXT;
ALTER TABLE sessions ADD COLUMN last_seen_at TEXT;

CREATE UNIQUE INDEX ux_sessions_token_hash ON sessions (token_hash) WHERE token_hash IS NOT NULL;
CREATE INDEX ix_sessions_user_id ON sessions (user_id);
