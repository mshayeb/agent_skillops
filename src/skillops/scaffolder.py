"""Scaffold a new spec-compliant Agent Skill from scratch."""

from __future__ import annotations

import re
from pathlib import Path

KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def scaffold_skill(
    target_root: Path | str,
    name: str,
    description: str | None = None,
    with_script: bool = True,
) -> Path:
    """Create a complete Agent Skill directory with SKILL.md, scripts/, and references/."""
    if not KEBAB_RE.match(name):
        raise ValueError(f"Skill name '{name}' must be lowercase kebab-case (e.g. 'api-contract-check').")

    root = Path(target_root) / name
    if root.exists():
        raise FileExistsError(f"Skill directory already exists: {root}")

    desc = description or (
        f"Run deterministic {name.replace('-', ' ')} checks and return an actionable summary. "
        f"Use when the user asks to run {name.replace('-', ' ')}. Don't use for unrelated prose editing."
    )

    (root / "references").mkdir(parents=True)
    if with_script:
        (root / "scripts").mkdir(parents=True)

    script_section = (
        "\n## Procedure\n"
        f"1. Run the deterministic helper: `python3 scripts/run.py <input-file>`.\n"
        "2. Inspect the JSON/Markdown output and verify any flagged findings.\n"
        "3. Present a concise summary with exact line references.\n"
        "\n## Resources\n"
        "- Script: [scripts/run.py](scripts/run.py)\n"
        "- Reference: [references/checklist.md](references/checklist.md)\n"
        if with_script
        else "\n## Procedure\n"
        "1. Gather the exact target files from the user request.\n"
        "2. Apply the rules in [references/checklist.md](references/checklist.md).\n"
        "3. Return a concise bulleted report.\n"
    )

    skill_md = f"""---
name: {name}
description: "{desc}"
version: 0.1.0
license: MIT
---

# {name.replace('-', ' ').title()}

## Goal
Deliver consistent, repeatable engineering output for `{name}` tasks without verbose filler.
{script_section}
## Guardrails
- Never fabricate file paths, command output, or test results.
- Keep responses focused on actionable findings only.
"""
    (root / "SKILL.md").write_text(skill_md, encoding="utf-8")

    (root / "references" / "checklist.md").write_text(
        f"# {name.replace('-', ' ').title()} Checklist\n\n"
        "- Verify inputs exist before running checks.\n"
        "- Flag blockers separately from minor suggestions.\n",
        encoding="utf-8",
    )

    if with_script:
        script_code = f'''#!/usr/bin/env python3
"""Deterministic helper script for the {name} skill."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def run(target: str) -> dict[str, object]:
    path = Path(target)
    if not path.is_file():
        return {{"status": "error", "message": f"File not found: {{target}}"}}
    lines = path.read_text(encoding="utf-8").splitlines()
    return {{
        "skill": "{name}",
        "status": "ok",
        "file": path.name,
        "line_count": len(lines),
    }}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({{"status": "error", "message": "Usage: run.py <file>"}}))
        sys.exit(2)
    result = run(sys.argv[1])
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] == "ok" else 1)
'''
        (root / "scripts" / "run.py").write_text(script_code, encoding="utf-8")

    return root
