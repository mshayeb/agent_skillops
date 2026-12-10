-- Zero-downtime safe migration
SET lock_timeout = '2s';
ALTER TABLE users ADD COLUMN tax_id TEXT DEFAULT '';
CREATE INDEX CONCURRENTLY idx_users_email ON users (email);
