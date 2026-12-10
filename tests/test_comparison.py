"""Tests verifying the runnable With Skill vs. Without Skill comparison example."""

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_compare_with_vs_without_skill():
    script_path = REPO_ROOT / "examples" / "compare_with_vs_without_skill.py"
    spec = importlib.util.spec_from_file_location("compare_with_vs_without_skill", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    result = module.run_comparison()
    without = result["without_skill"]
    with_skill = result["with_skill"]

    # Without skill: misses secret & warnings, exits 0 (cannot gate CI)
    assert without["routed_skill"] is None
    assert without["blockers_found"] == 0
    assert without["ci_exit_code"] == 0
    assert without["deterministic"] is False

    # With skill: routes to pr-reviewer, catches all 4 rules, exits 1 to block merge
    assert with_skill["routed_skill"] == "pr-reviewer"
    assert with_skill["blockers_found"] == 1
    assert with_skill["warnings_found"] == 3
    assert set(with_skill["rules_caught"]) == {
        "BLKR-SECRET",
        "WARN-DEBUG",
        "WARN-TODO",
        "WARN-NO-TESTS",
    }
    assert with_skill["recommendation"] == "REQUEST_CHANGES"
    assert with_skill["ci_exit_code"] == 1
    assert with_skill["deterministic"] is True
    assert with_skill["metadata_tokens"] < with_skill["body_tokens"]
