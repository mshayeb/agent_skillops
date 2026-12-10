"""Package and generate marketplace/GitHub release manifests for validated skills."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .validator import ValidationReport, validate_skill_dir


@dataclass
class PackageReport:
    skill_name: str
    manifest_path: Path | None
    manifest: dict[str, object]
    validation: ValidationReport

    @property
    def ok(self) -> bool:
        return self.validation.ok and self.manifest_path is not None


def package_skill(
    skill_dir: Path | str,
    output_dir: Path | str,
    repo_url: str = "https://github.com/mshayeb/agent_skillops",
) -> PackageReport:
    """Validate a skill and emit a marketplace-ready JSON manifest + install snippet."""
    root = Path(skill_dir)
    validation = validate_skill_dir(root)
    if not validation.ok or validation.document is None:
        return PackageReport(
            skill_name=validation.skill_name,
            manifest_path=None,
            manifest={},
            validation=validation,
        )

    doc = validation.document
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    version = str(doc.frontmatter.get("version", "0.1.0"))
    license_name = str(doc.frontmatter.get("license", "MIT"))
    manifest: dict[str, object] = {
        "schema_version": "1.0",
        "name": doc.name,
        "version": version,
        "license": license_name,
        "description": doc.description,
        "repository": repo_url,
        "install_command": f"npx skills add {repo_url.removeprefix('https://github.com/')} --skill {doc.name}",
        "tokens": {
            "metadata": doc.metadata_tokens,
            "body": doc.body_tokens,
            "total": doc.total_tokens,
        },
        "files": {
            "entrypoint": "SKILL.md",
            "scripts": doc.scripts,
            "references": doc.references,
            "assets": doc.assets,
        },
    }

    manifest_path = out / f"{doc.name}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    return PackageReport(
        skill_name=doc.name,
        manifest_path=manifest_path,
        manifest=manifest,
        validation=validation,
    )
