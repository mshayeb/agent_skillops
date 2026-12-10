#!/usr/bin/env python3
"""Deterministic Conventional Commits parser -> Markdown release notes."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

COMMIT_RE = re.compile(
    r"^(?:(?P<sha>[0-9a-f]{7,40})\s+)?(?P<type>feat|fix|perf|docs|refactor|chore|ci|test)"
    r"(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?:\s*(?P<subject>.+?)\s*$",
    re.IGNORECASE,
)


def parse_commits(lines: list[str]) -> dict[str, list[str]]:
    buckets: dict[str, list[str]] = {
        "breaking": [],
        "feat": [],
        "fix": [],
        "perf": [],
        "docs": [],
        "other": [],
    }
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = COMMIT_RE.match(line)
        if not match:
            buckets["other"].append(line)
            continue

        ctype = match.group("type").lower()
        scope = match.group("scope")
        subject = match.group("subject")
        sha = match.group("sha")
        prefix = f"**{scope}:** " if scope else ""
        suffix = f" (`{sha[:7]}`)" if sha else ""
        entry = f"- {prefix}{subject}{suffix}"

        if match.group("breaking") or "BREAKING CHANGE" in line.upper():
            buckets["breaking"].append(entry)
        elif ctype in ("feat", "fix", "perf", "docs"):
            buckets[ctype].append(entry)
        elif ctype not in ("chore", "ci", "test"):
            buckets["other"].append(entry)
    return buckets


def render_release_notes(
    commit_lines: list[str],
    version: str = "v0.1.0",
    template_path: Path | None = None,
) -> str:
    buckets = parse_commits(commit_lines)

    def _fmt(items: list[str], empty_label: str = "_None in this release._") -> str:
        return "\n".join(items) if items else empty_label

    if template_path is None:
        default_tpl = Path(__file__).resolve().parent.parent / "assets" / "release-template.md"
        template_path = default_tpl if default_tpl.is_file() else None

    if template_path and template_path.is_file():
        template = template_path.read_text(encoding="utf-8")
        return (
            template.replace("{{VERSION}}", version)
            .replace("{{BREAKING}}", _fmt(buckets["breaking"]))
            .replace("{{FEATURES}}", _fmt(buckets["feat"]))
            .replace("{{FIXES}}", _fmt(buckets["fix"]))
            .replace("{{PERF}}", _fmt(buckets["perf"]))
            .strip()
            + "\n"
        )

    return (
        f"# Release {version}\n\n"
        f"## Breaking Changes\n{_fmt(buckets['breaking'])}\n\n"
        f"## Features\n{_fmt(buckets['feat'])}\n\n"
        f"## Bug Fixes\n{_fmt(buckets['fix'])}\n\n"
        f"## Performance\n{_fmt(buckets['perf'])}\n"
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Generate Markdown release notes from commits.")
    parser.add_argument("commits_file", help="Path to a newline-delimited git log file.")
    parser.add_argument("--version", default="v1.0.0", help="Release version header.")
    args = parser.parse_args(argv)

    path = Path(args.commits_file)
    if not path.is_file():
        print(f"Error: commits file not found: {path}", file=sys.stderr)
        return 1

    lines = path.read_text(encoding="utf-8").splitlines()
    print(render_release_notes(lines, version=args.version), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
