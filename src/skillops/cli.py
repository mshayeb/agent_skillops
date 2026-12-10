"""Command-line interface for Agent SkillOps."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .packager import package_skill
from .parser import parse_skill_dir
from .router import discover_skills, route_prompt
from .runner import run_skill_script
from .scaffolder import scaffold_skill
from .validator import validate_skill_dir


def _cmd_validate(args: argparse.Namespace) -> int:
    target = Path(args.path)
    if (target / "SKILL.md").is_file():
        skill_dirs = [target]
    elif target.is_dir():
        skill_dirs = sorted(p for p in target.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
    else:
        print(f"Error: path not found: {target}", file=sys.stderr)
        return 2

    if not skill_dirs:
        print(f"No skills found under {target}", file=sys.stderr)
        return 1

    all_ok = True
    for sdir in skill_dirs:
        report = validate_skill_dir(sdir)
        status = "PASS" if report.ok else "FAIL"
        tokens = (
            f"meta~{report.document.metadata_tokens}t / body~{report.document.body_tokens}t"
            if report.document
            else "unparsed"
        )
        print(f"[{status}] {report.skill_name} ({tokens})")
        for issue in report.issues:
            print(f"  - {issue.severity.upper()} {issue.code}: {issue.message}")
        if not report.ok:
            all_ok = False

    return 0 if all_ok else 1


def _cmd_inspect(args: argparse.Namespace) -> int:
    doc = parse_skill_dir(args.path)
    payload = {
        "name": doc.name,
        "description": doc.description,
        "sections": doc.sections,
        "metadata_tokens": doc.metadata_tokens,
        "body_tokens": doc.body_tokens,
        "scripts": doc.scripts,
        "references": doc.references,
        "assets": doc.assets,
    }
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_route(args: argparse.Namespace) -> int:
    skills = discover_skills(args.skills_dir)
    matches = route_prompt(args.prompt, skills, threshold=args.threshold)
    if not matches:
        print("NO_MATCH: Agent stays in default mode (0 skill bodies loaded).")
        return 0
    for rank, match in enumerate(matches, start=1):
        mode = "EXPLICIT" if match.explicit else "AUTO"
        print(
            f"{rank}. {match.skill.name} | mode={mode} | score={match.score:.3f} "
            f"| terms={','.join(match.matched_terms)} | load_cost=~{match.skill.body_tokens} tokens"
        )
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    result = run_skill_script(args.skill_dir, script_name=args.script, args=args.script_args)
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    return result.returncode


def _cmd_init(args: argparse.Namespace) -> int:
    created = scaffold_skill(
        target_root=args.dir,
        name=args.name,
        description=args.description,
        with_script=not args.no_script,
    )
    print(f"Created skill at: {created}")
    return 0


def _cmd_package(args: argparse.Namespace) -> int:
    report = package_skill(args.skill_dir, args.out, repo_url=args.repo_url)
    if not report.ok:
        print(f"Packaging failed for {report.skill_name}:", file=sys.stderr)
        for err in report.validation.errors:
            print(f"  - {err.code}: {err.message}", file=sys.stderr)
        return 1
    print(f"Packaged {report.skill_name} -> {report.manifest_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skillops",
        description="Parse, validate, route, run, scaffold, and package AI Agent Skills.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate one skill directory or a folder of skills.")
    p_val.add_argument("path", help="Skill directory or parent skills/ directory.")
    p_val.set_defaults(func=_cmd_validate)

    p_ins = sub.add_parser("inspect", help="Print parsed SKILL.md structure and token budget as JSON.")
    p_ins.add_argument("path", help="Skill directory containing SKILL.md.")
    p_ins.set_defaults(func=_cmd_inspect)

    p_route = sub.add_parser("route", help="Simulate progressive-disclosure skill routing for a prompt.")
    p_route.add_argument("prompt", help="User prompt to test trigger matching against.")
    p_route.add_argument("--skills-dir", default="skills", help="Directory containing skill folders.")
    p_route.add_argument("--threshold", type=float, default=0.25, help="Minimum score threshold.")
    p_route.set_defaults(func=_cmd_route)

    p_run = sub.add_parser("run", help="Execute a skill's bundled deterministic helper script.")
    p_run.add_argument("skill_dir", help="Path to the skill directory.")
    p_run.add_argument("--script", default=None, help="Specific script filename inside scripts/.")
    p_run.add_argument("script_args", nargs=argparse.REMAINDER, help="Arguments passed to the script.")
    p_run.set_defaults(func=_cmd_run)

    p_init = sub.add_parser("init", help="Scaffold a brand-new spec-compliant skill.")
    p_init.add_argument("name", help="Kebab-case skill name (e.g., api-lint).")
    p_init.add_argument("--dir", default="skills", help="Target parent directory.")
    p_init.add_argument("--description", default=None, help="Custom frontmatter description.")
    p_init.add_argument("--no-script", action="store_true", help="Skip creating scripts/run.py.")
    p_init.set_defaults(func=_cmd_init)

    p_pkg = sub.add_parser("package", help="Validate and generate a marketplace JSON manifest.")
    p_pkg.add_argument("skill_dir", help="Path to the skill directory.")
    p_pkg.add_argument("--out", default="dist", help="Output directory for manifests.")
    p_pkg.add_argument(
        "--repo-url",
        default="https://github.com/mshayeb/agent_skillops",
        help="GitHub repository URL for install snippet.",
    )
    p_pkg.set_defaults(func=_cmd_package)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # Strip leading "--" if user passed `skillops run skills/pr-reviewer -- examples/sample_pr.diff`
    if getattr(args, "script_args", None) and args.script_args[0] == "--":
        args.script_args = args.script_args[1:]
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
