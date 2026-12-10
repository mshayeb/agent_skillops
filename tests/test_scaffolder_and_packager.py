"""Tests for scaffolding a new skill from scratch and packaging it for distribution."""

import json
from pathlib import Path

import pytest

from skillops.packager import package_skill
from skillops.runner import run_skill_script
from skillops.scaffolder import scaffold_skill
from skillops.validator import validate_skill_dir


def test_scaffold_validate_run_and_package_roundtrip(tmp_path: Path):
    skill_dir = scaffold_skill(tmp_path / "skills", "openapi-linter")
    assert (skill_dir / "SKILL.md").is_file()
    assert (skill_dir / "scripts" / "run.py").is_file()
    assert (skill_dir / "references" / "checklist.md").is_file()

    # Validate freshly scaffolded skill
    val = validate_skill_dir(skill_dir)
    assert val.ok, val.errors

    # Execute its generated helper script against a sample file
    sample = tmp_path / "spec.yaml"
    sample.write_text("openapi: 3.1.0\ninfo:\n  title: Demo\n", encoding="utf-8")
    run_res = run_skill_script(skill_dir, args=[str(sample)])
    assert run_res.ok
    payload = json.loads(run_res.stdout)
    assert payload["skill"] == "openapi-linter"
    assert payload["line_count"] == 3

    # Package for GitHub / marketplace release
    pkg = package_skill(
        skill_dir,
        output_dir=tmp_path / "dist",
        repo_url="https://github.com/mshayeb/agent_skillops",
    )
    assert pkg.ok
    assert pkg.manifest_path is not None and pkg.manifest_path.is_file()
    manifest = json.loads(pkg.manifest_path.read_text(encoding="utf-8"))
    assert manifest["name"] == "openapi-linter"
    assert "npx skills add mshayeb/agent_skillops --skill openapi-linter" == manifest["install_command"]


def test_scaffold_rejects_invalid_name(tmp_path: Path):
    with pytest.raises(ValueError, match="kebab-case"):
        scaffold_skill(tmp_path, "Invalid_Name!")
