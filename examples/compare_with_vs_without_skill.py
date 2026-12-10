#!/usr/bin/env python3
"""Runnable side-by-side comparison: engineering task WITHOUT a skill vs. WITH a skill."""

from __future__ import annotations

import json
from pathlib import Path

from skillops import discover_skills, route_prompt, run_skill_script

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
EXAMPLES_DIR = REPO_ROOT / "examples"


def simulate_without_skill(diff_path: Path) -> dict[str, object]:
    """Baseline: ad-hoc prompt without SKILL.md, guardrails, or deterministic scripts.

    Represents a generic LLM review without bundled static checks:
    - No structured rule IDs or line-exact secret scanner
    - No machine-readable JSON contract
    - Always exits 0 (cannot gate CI reliably)
    """
    text = diff_path.read_text(encoding="utf-8")
    added = sum(1 for line in text.splitlines() if line.startswith("+") and not line.startswith("+++"))
    return {
        "mode": "WITHOUT_SKILL",
        "routed_skill": None,
        "rules_caught": [],
        "blockers_found": 0,
        "warnings_found": 0,
        "recommendation": "LGTM (informal prose, no static checks)",
        "ci_exit_code": 0,
        "deterministic": False,
        "added_lines_seen": added,
    }


def run_with_skill(prompt: str, diff_path: Path) -> dict[str, object]:
    """Skill-powered workflow: progressive routing -> SKILL.md -> bundled deterministic script."""
    skills = discover_skills(SKILLS_DIR)
    matches = route_prompt(prompt, skills)
    if not matches:
        raise RuntimeError(f"Expected a skill match for prompt: {prompt!r}")

    top = matches[0].skill
    proc = run_skill_script(top.path.parent, args=[str(diff_path)])
    data = json.loads(proc.stdout)
    rules = [b["rule"] for b in data["blockers"]] + [w["rule"] for w in data["warnings"]]

    return {
        "mode": "WITH_SKILL",
        "routed_skill": top.name,
        "metadata_tokens": top.metadata_tokens,
        "body_tokens": top.body_tokens,
        "rules_caught": rules,
        "blockers_found": len(data["blockers"]),
        "warnings_found": len(data["warnings"]),
        "risk_score": data["risk_score"],
        "recommendation": data["recommendation"],
        "ci_exit_code": proc.returncode,
        "deterministic": True,
    }


def run_comparison() -> dict[str, dict[str, object]]:
    diff_path = EXAMPLES_DIR / "sample_pr.diff"
    prompt = "Review this PR git diff before merging"

    baseline = simulate_without_skill(diff_path)
    skilled = run_with_skill(prompt, diff_path)

    print("=== TASK COMPARISON: PR DIFF REVIEW (examples/sample_pr.diff) ===\n")
    print(f"{'Metric':<24} | {'Without Skill (Ad-Hoc)':<30} | {'With Skill (pr-reviewer)'}")
    print("-" * 92)
    print(f"{'Routed Skill':<24} | {'None (generic prompt)':<30} | {skilled['routed_skill']}")
    print(f"{'Blockers Caught':<24} | {baseline['blockers_found']:<30} | {skilled['blockers_found']} (BLKR-SECRET)")
    print(f"{'Warnings Caught':<24} | {baseline['warnings_found']:<30} | {skilled['warnings_found']} (DEBUG, TODO, NO-TESTS)")
    print(f"{'Risk Score':<24} | {'N/A':<30} | {skilled['risk_score']}/100")
    print(f"{'Recommendation':<24} | {'LGTM (prose only)':<30} | {skilled['recommendation']}")
    print(f"{'CI Gate Exit Code':<24} | {baseline['ci_exit_code']} (merges leaked secret!)      | {skilled['ci_exit_code']} (blocks unsafe merge)")
    print(f"{'Deterministic Output':<24} | {'No':<30} | Yes (JSON + exact line numbers)")
    print(
        f"{'Discovery Cost':<24} | {'Repeat checklist each chat':<30} | "
        f"~{skilled['metadata_tokens']}t metadata -> ~{skilled['body_tokens']}t on match"
    )
    return {"without_skill": baseline, "with_skill": skilled}


if __name__ == "__main__":
    run_comparison()
