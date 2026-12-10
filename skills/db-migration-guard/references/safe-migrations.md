# Zero-Downtime SQL Migration Patterns

1. **Expand & Contract:** Add new columns nullable -> deploy dual-write app -> backfill -> switch reads -> drop old column in a separate deploy.
2. **Concurrent Indexing:** Always prefer `CREATE INDEX CONCURRENTLY` on tables with live traffic so writes are not blocked.
3. **Lock Timeouts:** Set `SET lock_timeout = '2s';` at the top of DDL migrations so stuck locks fail fast instead of queueing every request.
