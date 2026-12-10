"""Integrity tests ensuring the Duckett-style book stays in sync with real repo files."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = REPO_ROOT / "book"


def test_book_assets_and_all_ten_chapters_exist():
    html_path = BOOK_DIR / "index.html"
    css_path = BOOK_DIR / "styles" / "duckett.css"
    js_path = BOOK_DIR / "scripts" / "book.js"

    assert html_path.is_file()
    assert css_path.is_file()
    assert js_path.is_file()

    html = html_path.read_text(encoding="utf-8")
    for ch in range(1, 11):
        assert f'id="ch{ch}"' in html, f"Missing Chapter {ch} anchor in book/index.html"

    # Ensure key back-matter and intro spreads exist
    for anchor in ("cover", "how-to-read", "how-agents-load", "history", "troubleshooting", "cheatsheets"):
        assert f'id="{anchor}"' in html, f"Missing section anchor #{anchor}"

    # Catch stray markdown-escaped dollar signs in HTML
    assert r"\$" not in html


def test_book_references_real_existing_repo_files():
    html = (BOOK_DIR / "index.html").read_text(encoding="utf-8")
    referenced_paths = [
        "skills/pr-reviewer/SKILL.md",
        "skills/db-migration-guard/SKILL.md",
        "skills/release-notes-gen/SKILL.md",
        "skills/release-notes-gen/assets/release-template.md",
        "examples/sample_pr.diff",
        "examples/sample_migration_unsafe.sql",
        "examples/sample_migration_safe.sql",
        "examples/sample_commits.txt",
        "examples/demo_run.py",
        "tests/test_router.py",
        "tests/test_validator.py",
        ".github/workflows/ci.yml",
    ]
    for rel in referenced_paths:
        assert rel in html, f"Expected book to reference {rel}"
        assert (REPO_ROOT / rel).is_file(), f"Book references missing repo file: {rel}"
