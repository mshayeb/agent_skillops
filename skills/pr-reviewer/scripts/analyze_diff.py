#!/usr/bin/env python3
"""Deterministic unified-diff analyzer used by the pr-reviewer Agent Skill."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SECRET_PATTERNS = [
    ("AWS Access Key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("Generic API Secret", re.compile(r"(?:api[_-]?key|secret[_-]?key|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{12,}['\"]", re.IGNORECASE)),
    ("Private Key Header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

DEBUG_PATTERN = re.compile(r"(?:\bconsole\.log\b|\bpdb\.set_trace\b|\bbreakpoint\s*\(|\bdebugger\s*;)")
TODO_PATTERN = re.compile(r"\b(?:FIXME|HACK|XXX)\b")


def analyze_diff_text(diff_text: str) -> dict[str, object]:
    files_changed: list[str] = []
    added_lines = 0
    removed_lines = 0
    blockers: list[dict[str, object]] = []
    warnings: list[dict[str, object]] = []

    current_file = "<unknown>"
    line_no = 0

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:].strip()
            if current_file not in files_changed:
                files_changed.append(current_file)
            continue
        if raw_line.startswith("@@ "):
            match = re.search(r"\+(\d+)", raw_line)
            line_no = int(match.group(1)) - 1 if match else 0
            continue
        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            added_lines += 1
            line_no += 1
            code = raw_line[1:]

            for label, pattern in SECRET_PATTERNS:
                if pattern.search(code):
                    blockers.append(
                        {
                            "rule": "BLKR-SECRET",
                            "file": current_file,
                            "line": line_no,
                            "message": f"Possible hardcoded secret ({label}) added in diff.",
                        }
                    )

            if DEBUG_PATTERN.search(code):
                warnings.append(
                    {
                        "rule": "WARN-DEBUG",
                        "file": current_file,
                        "line": line_no,
                        "message": "Debug statement left in added code.",
                    }
                )

            if TODO_PATTERN.search(code):
                warnings.append(
                    {
                        "rule": "WARN-TODO",
                        "file": current_file,
                        "line": line_no,
                        "message": "Unresolved FIXME/HACK marker in added code.",
                    }
                )
        elif raw_line.startswith("-") and not raw_line.startswith("---"):
            removed_lines += 1
        elif not raw_line.startswith("\\"):
            line_no += 1

    has_tests = any("test" in f.lower() for f in files_changed)
    has_code = any(
        f.endswith((".py", ".ts", ".js", ".go", ".rs", ".java")) and "test" not in f.lower()
        for f in files_changed
    )
    if has_code and not has_tests:
        warnings.append(
            {
                "rule": "WARN-NO-TESTS",
                "file": files_changed[0] if files_changed else "<diff>",
                "line": 0,
                "message": "Production source files changed without accompanying test updates.",
            }
        )

    risk_score = min(100, (len(blockers) * 45) + (len(warnings) * 12) + (added_lines // 25) * 5)
    recommendation = "REQUEST_CHANGES" if blockers else ("COMMENT" if warnings else "APPROVE")

    return {
        "files_changed": files_changed,
        "added_lines": added_lines,
        "removed_lines": removed_lines,
        "risk_score": risk_score,
        "recommendation": recommendation,
        "blockers": blockers,
        "warnings": warnings,
    }


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(json.dumps({"error": "Usage: analyze_diff.py <diff-file>"}))
        return 2
    diff_path = Path(argv[1])
    if not diff_path.is_file():
        print(json.dumps({"error": f"Diff file not found: {diff_path}"}))
        return 1
    result = analyze_diff_text(diff_path.read_text(encoding="utf-8"))
    print(json.dumps(result, indent=2))
    return 0 if result["recommendation"] != "REQUEST_CHANGES" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
