"""Tests for SKILL.md YAML frontmatter parsing and progressive disclosure token metrics."""

from pathlib import Path

import pytest

from skillops.parser import parse_skill_dir, parse_skill_md

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_parse_valid_skill_md_with_lists_and_sections():
    raw = """---
name: sample-skill
description: "Check API contracts. Use when validating OpenAPI specs."
version: 1.0.0
triggers:
  - openapi
  - swagger
---

# Sample Skill

## Goal
Validate API schemas cleanly.

## Guardrails
- Never modify production data.
"""
    doc = parse_skill_md(raw)
    assert doc.name == "sample-skill"
    assert "OpenAPI" in doc.description
    assert doc.frontmatter["triggers"] == ["openapi", "swagger"]
    assert doc.sections == ["Sample Skill", "Goal", "Guardrails"]
    assert doc.metadata_tokens > 0
    assert doc.body_tokens > 0
    assert doc.total_tokens == doc.metadata_tokens + doc.body_tokens


def test_parse_folded_yaml_description():
    raw = """---
name: folded-desc
description: >
  Audit Terraform plans for destructive actions.
  Use when reviewing infrastructure diffs.
---

# Terraform Audit
Run terraform plan first.
"""
    doc = parse_skill_md(raw)
    assert doc.description == (
        "Audit Terraform plans for destructive actions. "
        "Use when reviewing infrastructure diffs."
    )


def test_parse_missing_frontmatter_raises():
    with pytest.raises(ValueError, match="YAML frontmatter"):
        parse_skill_md("# Missing frontmatter\nJust plain markdown.")


def test_parse_skill_dir_discovers_subdirectories():
    doc = parse_skill_dir(REPO_ROOT / "skills" / "release-notes-gen")
    assert doc.name == "release-notes-gen"
    assert "scripts/generate_notes.py" in doc.scripts
    assert "references/conventional-commits.md" in doc.references
    assert "assets/release-template.md" in doc.assets
    assert doc.metadata_tokens < doc.body_tokens
