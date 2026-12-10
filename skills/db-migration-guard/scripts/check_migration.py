#!/usr/bin/env python3
"""Deterministic SQL migration safety linter for the db-migration-guard skill."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RULES: list[tuple[str, str, re.Pattern[str], str, str]] = [
    (
        "MIG001",
        "HIGH",
        re.compile(r"\bDROP\s+TABLE\b", re.IGNORECASE),
        "Irreversible DROP TABLE detected.",
        "Archive or rename the table first, verify zero reads, then drop in a follow-up release.",
    ),
    (
        "MIG002",
        "HIGH",
        re.compile(r"\bTRUNCATE\s+TABLE\b|\bTRUNCATE\b", re.IGNORECASE),
        "TRUNCATE wipes all rows and acquires an ACCESS EXCLUSIVE lock.",
        "Use batched DELETE statements or move data to an archive table.",
    ),
    (
        "MIG003",
        "HIGH",
        re.compile(r"\bALTER\s+TABLE\b[^;]*\bDROP\s+COLUMN\b", re.IGNORECASE),
        "DROP COLUMN can break running application instances during rolling deploys.",
        "Stop reading/writing the column in app code first; drop the column in the next release.",
    ),
    (
        "MIG004",
        "MEDIUM",
        re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?!CONCURRENTLY\b)", re.IGNORECASE),
        "CREATE INDEX without CONCURRENTLY locks writes on the table.",
        "Use CREATE INDEX CONCURRENTLY (outside a transaction block).",
    ),
    (
        "MIG005",
        "MEDIUM",
        re.compile(r"\bADD\s+COLUMN\b(?![^;]*\bDEFAULT\b)[^;]*\bNOT\s+NULL\b", re.IGNORECASE),
        "Adding a NOT NULL column without a DEFAULT fails on non-empty tables.",
        "Add the column nullable, backfill in batches, then add a NOT NULL constraint.",
    ),
]


def check_migration_sql(sql_text: str) -> dict[str, object]:
    findings: list[dict[str, object]] = []
    # Strip single-line SQL comments before scanning statements
    cleaned = re.sub(r"--[^\n]*", "", sql_text)
    statements = [s.strip() for s in cleaned.split(";") if s.strip()]

    for idx, stmt in enumerate(statements, start=1):
        for rule_id, severity, pattern, message, fix in RULES:
            if pattern.search(stmt):
                findings.append(
                    {
                        "rule": rule_id,
                        "severity": severity,
                        "statement_index": idx,
                        "statement_preview": " ".join(stmt.split())[:120],
                        "message": message,
                        "safe_alternative": fix,
                    }
                )

    high_count = sum(1 for f in findings if f["severity"] == "HIGH")
    safe_to_apply = len(findings) == 0

    return {
        "statement_count": len(statements),
        "safe_to_apply": safe_to_apply,
        "high_severity_count": high_count,
        "findings": findings,
    }


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(json.dumps({"error": "Usage: check_migration.py <migration.sql>"}))
        return 2
    sql_path = Path(argv[1])
    if not sql_path.is_file():
        print(json.dumps({"error": f"SQL file not found: {sql_path}"}))
        return 1
    result = check_migration_sql(sql_path.read_text(encoding="utf-8"))
    print(json.dumps(result, indent=2))
    return 0 if result["safe_to_apply"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
