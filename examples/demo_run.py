#!/usr/bin/env python3
"""End-to-end runnable demo covering every chapter of AGENT SKILLS."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from skillops import (
    discover_skills,
    package_skill,
    route_prompt,
    run_skill_script,
    scaffold_skill,
    validate_skill_dir,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
EXAMPLES_DIR = REPO_ROOT / "examples"


def run_demo() -> dict[str, object]:
    print("=== AGENT SKILLOPS: END-TO-END BOOK DEMO ===\n")

    # 1. Discover & Validate all bundled skills (Chapters 1-3)
    skills = discover_skills(SKILLS_DIR)
    print(f"[1] Discovered {len(skills)} skills (metadata loaded first):")
    validation_summary: dict[str, bool] = {}
    for skill in skills:
        report = validate_skill_dir(skill.path.parent)
        validation_summary[skill.name] = report.ok
        print(
            f"    - {skill.name}: valid={report.ok} "
            f"(metadata~{skill.metadata_tokens} tokens, body~{skill.body_tokens} tokens)"
        )

    # 2. Simulate Progressive Disclosure Routing (Chapter 2 & 7)
    prompts = [
        "Please review this git diff before I merge the PR",
        "Check my SQL migration for dangerous ALTER TABLE locks",
        "Generate Markdown release notes from conventional commits",
        "Write a haiku about coffee",
    ]
    print("\n[2] Prompt Routing (Positive & Negative Trigger Tests):")
    routing_results: dict[str, str | None] = {}
    for prompt in prompts:
        matches = route_prompt(prompt, skills)
        winner = matches[0].skill.name if matches else None
        routing_results[prompt] = winner
        print(f"    Prompt: {prompt!r}\n      -> Routed to: {winner or 'NONE (0 skill bodies loaded)'}")

    # 3. Execute Every Bundled Skill Script (Chapters 1, 5, 6)
    print("\n[3] Running Bundled Deterministic Skill Scripts:")
    pr_res = run_skill_script(SKILLS_DIR / "pr-reviewer", args=[str(EXAMPLES_DIR / "sample_pr.diff")])
    pr_data = json.loads(pr_res.stdout)
    print(
        f"    - pr-reviewer: recommendation={pr_data['recommendation']}, "
        f"blockers={len(pr_data['blockers'])}, warnings={len(pr_data['warnings'])}"
    )

    mig_res = run_skill_script(
        SKILLS_DIR / "db-migration-guard",
        args=[str(EXAMPLES_DIR / "sample_migration_unsafe.sql")],
    )
    mig_data = json.loads(mig_res.stdout)
    print(
        f"    - db-migration-guard: safe_to_apply={mig_data['safe_to_apply']}, "
        f"findings={len(mig_data['findings'])}"
    )

    rel_res = run_skill_script(
        SKILLS_DIR / "release-notes-gen",
        args=[str(EXAMPLES_DIR / "sample_commits.txt"), "--version", "v1.0.0"],
    )
    print("    - release-notes-gen preview:")
    for line in rel_res.stdout.splitlines()[:6]:
        print(f"        {line}")

    # 4. Scaffold + Validate + Package a New Skill from Scratch (Chapters 4, 8, 9)
    print("\n[4] Scaffold -> Validate -> Package a New Skill from Scratch:")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        new_skill_dir = scaffold_skill(tmp_path / "skills", "api-contract-check")
        pkg = package_skill(new_skill_dir, tmp_path / "dist")
        print(f"    - Scaffolded: {new_skill_dir.name}/SKILL.md")
        print(f"    - Validation passed: {pkg.validation.ok}")
        print(f"    - Marketplace install cmd: {pkg.manifest['install_command']}")

    print("\n=== DEMO COMPLETE ===")
    return {
        "discovered": len(skills),
        "all_valid": all(validation_summary.values()),
        "routing": routing_results,
        "pr_recommendation": pr_data["recommendation"],
        "migration_findings": len(mig_data["findings"]),
        "release_notes_ok": rel_res.ok,
    }


if __name__ == "__main__":
    run_demo()
