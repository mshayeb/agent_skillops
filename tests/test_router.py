"""Tests for progressive-disclosure skill discovery and trigger routing."""

from pathlib import Path

from skillops.router import discover_skills, route_prompt

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_discover_and_route_positive_prompts():
    skills = discover_skills(REPO_ROOT / "skills")
    assert {s.name for s in skills} == {
        "db-migration-guard",
        "pr-reviewer",
        "release-notes-gen",
    }

    pr_matches = route_prompt("Review this PR git diff before merging", skills)
    assert [m.skill.name for m in pr_matches] == ["pr-reviewer"]
    assert "before" not in pr_matches[0].matched_terms
    assert "merg" not in pr_matches[0].matched_terms
    assert "merge" in pr_matches[0].matched_terms

    mig_matches = route_prompt("Check my SQL migration with ALTER TABLE for locks", skills)
    assert [m.skill.name for m in mig_matches] == ["db-migration-guard"]

    rel_matches = route_prompt("Create Markdown release notes and changelog from commits", skills)
    assert [m.skill.name for m in rel_matches] == ["release-notes-gen"]


def test_route_explicit_slash_command_overrides_scoring():
    skills = discover_skills(REPO_ROOT / "skills")
    matches = route_prompt("/db-migration-guard inspect this file", skills)
    assert matches
    assert matches[0].skill.name == "db-migration-guard"
    assert matches[0].explicit is True
    assert matches[0].score == 1.0


def test_route_unrelated_prompt_does_not_false_trigger():
    skills = discover_skills(REPO_ROOT / "skills")
    assert route_prompt("Write a poem about mountain weather", skills) == []
    assert route_prompt("Run a read-only SELECT analytics query on orders", skills) == []
