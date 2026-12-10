"""Integration tests executing every bundled Agent Skill script against real sample inputs."""

import json
from pathlib import Path

from skillops.runner import run_skill_script

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
EXAMPLES_DIR = REPO_ROOT / "examples"


def test_pr_reviewer_flags_secret_debug_and_missing_tests():
    result = run_skill_script(
        SKILLS_DIR / "pr-reviewer",
        args=[str(EXAMPLES_DIR / "sample_pr.diff")],
    )
    # Non-zero exit code signals REQUEST_CHANGES in CI
    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert data["recommendation"] == "REQUEST_CHANGES"
    assert data["files_changed"] == ["src/payments.py"]
    blocker_rules = {b["rule"] for b in data["blockers"]}
    warning_rules = {w["rule"] for w in data["warnings"]}
    assert "BLKR-SECRET" in blocker_rules
    assert {"WARN-DEBUG", "WARN-TODO", "WARN-NO-TESTS"} <= warning_rules


def test_db_migration_guard_catches_unsafe_and_approves_safe_sql():
    unsafe = run_skill_script(
        SKILLS_DIR / "db-migration-guard",
        args=[str(EXAMPLES_DIR / "sample_migration_unsafe.sql")],
    )
    assert unsafe.returncode == 1
    unsafe_data = json.loads(unsafe.stdout)
    assert unsafe_data["safe_to_apply"] is False
    found_rules = {f["rule"] for f in unsafe_data["findings"]}
    assert {"MIG001", "MIG004", "MIG005"} <= found_rules

    safe = run_skill_script(
        SKILLS_DIR / "db-migration-guard",
        args=[str(EXAMPLES_DIR / "sample_migration_safe.sql")],
    )
    assert safe.ok
    safe_data = json.loads(safe.stdout)
    assert safe_data["safe_to_apply"] is True
    assert safe_data["findings"] == []


def test_release_notes_gen_renders_categorized_markdown():
    result = run_skill_script(
        SKILLS_DIR / "release-notes-gen",
        args=[str(EXAMPLES_DIR / "sample_commits.txt"), "--version", "v2.0.0"],
    )
    assert result.ok
    output = result.stdout
    assert "# Release v2.0.0" in output
    assert "## Breaking Changes" in output
    assert output.count("enforce explicit threshold parameter") == 1
    assert "## Features" in output
    assert "add skillops package command" in output
    assert "## Bug Fixes" in output
    assert "## Performance" in output
    # Maintenance commits (chore) are intentionally excluded from user-facing notes
    assert "bump pytest" not in output
