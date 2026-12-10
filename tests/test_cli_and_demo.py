"""End-to-end tests for the skillops CLI and examples/demo_run.py."""

import json
from pathlib import Path

from skillops.cli import main as cli_main

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_cli_validate_and_inspect(capsys):
    rc = cli_main(["validate", str(REPO_ROOT / "skills")])
    assert rc == 0
    out = capsys.readouterr().out
    assert "[PASS] pr-reviewer" in out
    assert "[PASS] db-migration-guard" in out
    assert "[PASS] release-notes-gen" in out

    rc_ins = cli_main(["inspect", str(REPO_ROOT / "skills" / "pr-reviewer")])
    assert rc_ins == 0
    data = json.loads(capsys.readouterr().out)
    assert data["name"] == "pr-reviewer"
    assert "scripts/analyze_diff.py" in data["scripts"]


def test_cli_route_run_init_and_package(tmp_path: Path, capsys):
    rc_route = cli_main(
        [
            "route",
            "Generate release notes from conventional commits",
            "--skills-dir",
            str(REPO_ROOT / "skills"),
        ]
    )
    assert rc_route == 0
    assert "release-notes-gen" in capsys.readouterr().out

    rc_run = cli_main(
        [
            "run",
            str(REPO_ROOT / "skills" / "release-notes-gen"),
            "--",
            str(REPO_ROOT / "examples" / "sample_commits.txt"),
            "--version",
            "v1.2.3",
        ]
    )
    assert rc_run == 0
    assert "# Release v1.2.3" in capsys.readouterr().out

    rc_init = cli_main(["init", "k8s-manifest-audit", "--dir", str(tmp_path / "skills")])
    assert rc_init == 0
    capsys.readouterr()

    rc_pkg = cli_main(
        [
            "package",
            str(tmp_path / "skills" / "k8s-manifest-audit"),
            "--out",
            str(tmp_path / "dist"),
        ]
    )
    assert rc_pkg == 0
    assert (tmp_path / "dist" / "k8s-manifest-audit.manifest.json").is_file()


def test_end_to_end_demo_script():
    import importlib.util

    demo_path = REPO_ROOT / "examples" / "demo_run.py"
    spec = importlib.util.spec_from_file_location("demo_run", demo_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    summary = module.run_demo()
    assert summary["discovered"] == 3
    assert summary["all_valid"] is True
    assert summary["pr_recommendation"] == "REQUEST_CHANGES"
    assert summary["migration_findings"] == 3
    assert summary["release_notes_ok"] is True
