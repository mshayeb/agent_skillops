"""Safe execution wrapper for bundled skill scripts."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .parser import parse_skill_dir


@dataclass
class ScriptRunResult:
    skill_name: str
    script_path: Path
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0


def run_skill_script(
    skill_dir: Path | str,
    script_name: str | None = None,
    args: list[str] | None = None,
    timeout: int = 30,
) -> ScriptRunResult:
    """Execute a Python script inside a skill's scripts/ directory."""
    root = Path(skill_dir).resolve()
    doc = parse_skill_dir(root)

    if not doc.scripts:
        raise FileNotFoundError(f"Skill '{doc.name}' has no bundled scripts in scripts/.")

    if script_name is None:
        selected = root / doc.scripts[0]
    else:
        candidate = root / script_name
        if not candidate.is_file():
            candidate = root / "scripts" / script_name
        if not candidate.is_file():
            raise FileNotFoundError(f"Script '{script_name}' not found in {root}/scripts/.")
        selected = candidate.resolve()

    # Prevent path traversal outside the skill directory
    if root not in selected.parents:
        raise ValueError(f"Refusing to execute script outside skill directory: {selected}")

    cmd = [sys.executable, str(selected), *(args or [])]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return ScriptRunResult(
        skill_name=doc.name,
        script_path=selected,
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
    )
