---
name: db-migration-guard
description: "Check SQL database migration files for destructive DDL, table locks, and zero-downtime hazards before deployment. Use when reviewing SQL migrations, schema changes, or ALTER TABLE scripts. Don't use for read-only SELECT queries or analytics."
version: 1.0.0
license: MIT
triggers:
  - sql migration
  - schema change
  - alter table
  - database migration
---

# Database Migration Guard

## Goal
Prevent production outages and accidental data loss by auditing SQL migration scripts with deterministic rules before applying them.

## Procedure
1. Execute the migration linter:
   ```bash
   python3 scripts/check_migration.py <migration.sql>
   ```
2. Inspect every `HIGH` and `MEDIUM` finding in the returned JSON.
3. For each unsafe statement, propose the zero-downtime alternative from [references/safe-migrations.md](references/safe-migrations.md).

## Guardrails
- Never recommend running a `HIGH` severity migration directly on production without an expand-and-contract plan.
- Always distinguish lock hazards (`CREATE INDEX` without `CONCURRENTLY`) from irreversible data loss (`DROP TABLE`, `TRUNCATE`).
