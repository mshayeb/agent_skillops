"""Zero-dependency SKILL.md parser supporting YAML frontmatter and progressive disclosure metrics."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.DOTALL)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)


@dataclass
class SkillDocument:
    """Structured representation of a parsed SKILL.md file and its skill folder."""

    name: str
    description: str
    body: str
    frontmatter: dict[str, str | list[str]]
    path: Path
    sections: list[str] = field(default_factory=list)
    scripts: list[str] = field(default_factory=list)
    references: list[str] = field(default_factory=list)
    assets: list[str] = field(default_factory=list)

    @property
    def metadata_tokens(self) -> int:
        """Approximate tokens loaded at discovery time (name + description only)."""
        text = f"{self.name}: {self.description}"
        return max(1, math.ceil(len(text.split()) * 1.35))

    @property
    def body_tokens(self) -> int:
        """Approximate tokens loaded only when the skill is triggered."""
        if not self.body.strip():
            return 0
        return math.ceil(len(self.body.split()) * 1.35)

    @property
    def total_tokens(self) -> int:
        return self.metadata_tokens + self.body_tokens


def _parse_simple_yaml(raw_yaml: str) -> dict[str, str | list[str]]:
    """Parse flat YAML key/values, folded strings, and simple lists without external deps."""
    data: dict[str, str | list[str]] = {}
    lines = raw_yaml.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        if ":" not in line:
            raise ValueError(f"Invalid YAML frontmatter line: {line!r}")

        key, raw_val = line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()

        # Block scalar (> or |)
        if val in (">", "|", ">-", "|-"):
            block_lines: list[str] = []
            i += 1
            while i < len(lines) and (lines[i].startswith("  ") or lines[i].startswith("\t") or not lines[i].strip()):
                block_lines.append(lines[i].strip())
                i += 1
            joiner = " " if val.startswith(">") else "\n"
            data[key] = joiner.join(part for part in block_lines if part).strip()
            continue

        # YAML list on following lines
        if val == "":
            items: list[str] = []
            i += 1
            while i < len(lines) and lines[i].lstrip().startswith("- "):
                item = lines[i].lstrip()[2:].strip().strip('"').strip("'")
                items.append(item)
                i += 1
            data[key] = items
            continue

        # Inline list: [a, b, c]
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            if not inner:
                data[key] = []
            else:
                data[key] = [
                    part.strip().strip('"').strip("'")
                    for part in inner.split(",")
                    if part.strip()
                ]
            i += 1
            continue

        data[key] = val.strip('"').strip("'")
        i += 1

    return data


def parse_skill_md(content: str, path: Path | str = Path("SKILL.md")) -> SkillDocument:
    """Parse raw SKILL.md markdown text into a SkillDocument."""
    match = FRONTMATTER_RE.match(content)
    if not match:
        raise ValueError("SKILL.md must begin with YAML frontmatter enclosed in '---' fences.")

    raw_yaml, body = match.group(1), match.group(2).strip()
    frontmatter = _parse_simple_yaml(raw_yaml)

    name = frontmatter.get("name", "")
    description = frontmatter.get("description", "")
    if not isinstance(name, str) or not isinstance(description, str):
        raise ValueError("Frontmatter 'name' and 'description' must be strings.")

    sections = [m.group(2).strip() for m in HEADING_RE.finditer(body)]

    return SkillDocument(
        name=name.strip(),
        description=description.strip(),
        body=body,
        frontmatter=frontmatter,
        path=Path(path),
        sections=sections,
    )


def parse_skill_dir(skill_dir: Path | str) -> SkillDocument:
    """Load and parse a skill directory containing SKILL.md and optional subdirs."""
    root = Path(skill_dir)
    skill_md = root / "SKILL.md"
    if not skill_md.is_file():
        raise FileNotFoundError(f"Missing SKILL.md in {root}")

    doc = parse_skill_md(skill_md.read_text(encoding="utf-8"), path=skill_md)

    for folder_name, attr in (
        ("scripts", "scripts"),
        ("references", "references"),
        ("assets", "assets"),
    ):
        subdir = root / folder_name
        if subdir.is_dir():
            files = sorted(
                str(p.relative_to(root))
                for p in subdir.rglob("*")
                if p.is_file() and not p.name.startswith(".") and "__pycache__" not in p.parts
            )
            setattr(doc, attr, files)

    return doc
