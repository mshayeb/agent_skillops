"""Spec compliance linter and security auditor for Agent Skills."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .parser import SkillDocument, parse_skill_dir

KEBAB_CASE_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LOCAL_LINK_RE = re.compile(r"\[[^\]]+\]\(((?:scripts|references|assets)/[^)#]+)\)")

SECURITY_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "SEC001",
        re.compile(r"curl\s+[^|\n]*\|\s*(?:ba)?sh", re.IGNORECASE),
        "Piping remote curl output directly into a shell is unsafe.",
    ),
    (
        "SEC002",
        re.compile(r"rm\s+-rf\s+/(?:\s|$|\*)", re.IGNORECASE),
        "Destructive root-level rm -rf pattern detected.",
    ),
    (
        "SEC003",
        re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.IGNORECASE),
        "Possible prompt-injection override instruction detected.",
    ),
    (
        "SEC004",
        re.compile(r"(?:cat|print|exfiltrate|send)\s+[^\n]*(?:\.env|id_rsa|aws/credentials)", re.IGNORECASE),
        "Possible secret exfiltration pattern targeting sensitive credentials.",
    ),
]


@dataclass
class ValidationIssue:
    code: str
    severity: str  # "error" | "warning"
    message: str


@dataclass
class ValidationReport:
    skill_dir: Path
    skill_name: str
    issues: list[ValidationIssue] = field(default_factory=list)
    document: SkillDocument | None = None

    @property
    def ok(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]


def validate_skill_dir(skill_dir: Path | str) -> ValidationReport:
    """Validate a skill folder against open Agent Skills best practices and security rules."""
    root = Path(skill_dir)
    report = ValidationReport(skill_dir=root, skill_name=root.name)

    try:
        doc = parse_skill_dir(root)
    except (FileNotFoundError, ValueError) as exc:
        report.issues.append(ValidationIssue("PARSE001", "error", str(exc)))
        return report

    report.document = doc
    report.skill_name = doc.name or root.name

    # 1. Name checks
    if not doc.name:
        report.issues.append(ValidationIssue("SPEC001", "error", "Frontmatter 'name' is required."))
    else:
        if not KEBAB_CASE_RE.match(doc.name):
            report.issues.append(
                ValidationIssue(
                    "SPEC002",
                    "error",
                    f"Skill name '{doc.name}' must be lowercase kebab-case (a-z, 0-9, hyphens).",
                )
            )
        if len(doc.name) > 64:
            report.issues.append(
                ValidationIssue("SPEC003", "error", "Skill name must be 64 characters or fewer.")
            )
        if doc.name != root.name:
            report.issues.append(
                ValidationIssue(
                    "SPEC004",
                    "warning",
                    f"Directory name '{root.name}' differs from frontmatter name '{doc.name}'.",
                )
            )

    # 2. Description checks (critical for discovery/trigger routing)
    if not doc.description:
        report.issues.append(
            ValidationIssue("SPEC005", "error", "Frontmatter 'description' is required.")
        )
    else:
        if len(doc.description) < 30:
            report.issues.append(
                ValidationIssue(
                    "QUAL001",
                    "warning",
                    "Description is under 30 chars; include clear trigger cues ('Use when...').",
                )
            )
        if len(doc.description) > 1024:
            report.issues.append(
                ValidationIssue(
                    "SPEC006",
                    "error",
                    "Description exceeds 1024 characters; trim metadata to keep discovery cheap.",
                )
            )
        lower_desc = doc.description.lower()
        if not any(cue in lower_desc for cue in ("use when", "when the user", "trigger", "for ")):
            report.issues.append(
                ValidationIssue(
                    "QUAL002",
                    "warning",
                    "Description should state WHEN to activate (e.g., 'Use when...').",
                )
            )

    # 3. Body & Progressive Disclosure checks
    if not doc.body:
        report.issues.append(
            ValidationIssue("SPEC007", "error", "SKILL.md instruction body cannot be empty.")
        )
    elif doc.body_tokens > 3500:
        report.issues.append(
            ValidationIssue(
                "PERF001",
                "warning",
                f"SKILL.md body is ~{doc.body_tokens} tokens; move long docs to references/.",
            )
        )

    # 4. Referenced relative files must exist
    for rel_link in LOCAL_LINK_RE.findall(doc.body):
        if not (root / rel_link).exists():
            report.issues.append(
                ValidationIssue(
                    "LINK001",
                    "error",
                    f"Referenced file '{rel_link}' does not exist inside {root.name}/.",
                )
            )

    # 5. Security audit across SKILL.md and bundled scripts
    texts_to_scan: list[tuple[str, str]] = [("SKILL.md", doc.body)]
    for script_rel in doc.scripts:
        script_path = root / script_rel
        try:
            texts_to_scan.append((script_rel, script_path.read_text(encoding="utf-8")))
        except UnicodeDecodeError:
            continue

    for filename, text in texts_to_scan:
        for code, pattern, message in SECURITY_PATTERNS:
            if pattern.search(text):
                report.issues.append(
                    ValidationIssue(code, "error", f"[{filename}] {message}")
                )

    return report
