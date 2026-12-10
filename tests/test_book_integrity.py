"""Integrity tests ensuring the visual book, PDF, and metadata stay in sync with repo files."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = REPO_ROOT / "book"


def test_book_assets_pdf_and_all_ten_chapters_exist():
    html_path = BOOK_DIR / "index.html"
    css_path = BOOK_DIR / "styles" / "book.css"
    js_path = BOOK_DIR / "scripts" / "book.js"
    pdf_path = BOOK_DIR / "agent-skills-handbook.pdf"

    assert html_path.is_file()
    assert css_path.is_file()
    assert js_path.is_file()
    assert pdf_path.is_file()
    assert pdf_path.read_bytes().startswith(b"%PDF-")

    html = html_path.read_text(encoding="utf-8")
    for ch in range(1, 11):
        assert f'id="ch{ch}"' in html, f"Missing Chapter {ch} anchor in book/index.html"

    for anchor in (
        "cover",
        "how-to-read",
        "how-agents-load",
        "history",
        "ch1-compare",
        "troubleshooting",
        "cheatsheets",
        "colophon",
    ):
        assert f'id="{anchor}"' in html, f"Missing section anchor #{anchor}"

    # Author & code repository attribution must be present
    assert "Mohammed Alshayeb" in html
    assert "mshayeb@gmail.com" in html
    assert "https://github.com/mshayeb/agent_skillops" in html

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
        "examples/compare_with_vs_without_skill.py",
        "tests/test_router.py",
        "tests/test_validator.py",
        ".github/workflows/ci.yml",
    ]
    for rel in referenced_paths:
        assert rel in html, f"Expected book to reference {rel}"
        assert (REPO_ROOT / rel).is_file(), f"Book references missing repo file: {rel}"


def test_no_unrelated_book_references_in_project():
    excluded_dirs = {".git", ".venv", ".pytest_cache", "__pycache__", "agent_skillops.egg-info"}
    forbidden = ("duckett", "html & css", "html and css")
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file() or any(part in excluded_dirs for part in path.parts):
            continue
        if path.suffix in {".pdf", ".pyc", ".png", ".jpg"}:
            continue
        if path.name == "test_book_integrity.py":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
        for word in forbidden:
            assert word not in text, f"Unexpected reference {word!r} found in {path.relative_to(REPO_ROOT)}"
