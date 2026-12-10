-- Demo unsafe production migration
ALTER TABLE users ADD COLUMN tax_id TEXT NOT NULL;
CREATE INDEX idx_users_email ON users (email);
DROP TABLE legacy_sessions;
