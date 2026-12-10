# AGENT SKILLS: Design, Build, and Ship Reusable AI Capabilities

**Author:** Mohammed Alshayeb (<mshayeb@gmail.com>)  
**Code Repository:** https://github.com/mshayeb/agent_skillops

<p align="center">
  <a href="https://github.com/mshayeb/agent_skillops">
    <img src="assets/linkedin-poster.jpg" alt="AGENT SKILLS: Design, Build, and Ship Reusable AI Capabilities" width="420" />
  </a>
</p>

A visual, code-first engineering handbook plus a working, `pytest`-verified Python toolkit and runnable Agent Skills library.

> Built for technical engineers who want to read fast, skip fluff, and ship real AI Agent Skills from scratch to GitHub, skills marketplaces, and revenue.

---

## Repository Contents

| Path | Description |
| --- | --- |
| `book/agent-skills-handbook.pdf` | Full print-ready PDF edition of the 10-chapter handbook with clickable code repo links. |
| `book/index.html` | Interactive HTML/CSS edition of the handbook (searchable sidebar + copyable code + PDF export). |
| `assets/linkedin-poster.pdf` | Clickable LinkedIn launch poster PDF (links directly to `https://github.com/mshayeb/agent_skillops`). |
| `src/skillops/` | Zero-dependency Python library & `skillops` CLI (`validate`, `inspect`, `route`, `run`, `init`, `package`). |
| `skills/pr-reviewer/` | Runnable PR diff audit skill (catches leaked secrets, debug statements, missing tests). |
| `skills/db-migration-guard/` | Runnable SQL migration safety linter (catches `DROP TABLE`, table locks, unsafe `NOT NULL`). |
| `skills/release-notes-gen/` | Capstone skill built across Part 2 & packaged in Part 3 (Conventional Commits -> Markdown). |
| `examples/` | Real sample diff, unsafe/safe SQL migrations, commit log, and `demo_run.py`. |
| `tests/` | Full `pytest` suite verifying parsing, routing, security linting, skill scripts, CLI, demo, and book integrity. |
| `.github/workflows/ci.yml` | GitHub Actions workflow validating every skill and running `pytest` on every push. |

---

## Quick Start (2 Minutes)

### 1. Clone and install locally
```bash
git clone https://github.com/mshayeb/agent_skillops.git
cd agent_skillops

python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Run the full `pytest` verification suite
```bash
pytest -v
```

### 3. Run the end-to-end demo & With-vs-Without Skill comparison
```bash
python3 examples/demo_run.py
python3 examples/compare_with_vs_without_skill.py
```

### 4. Read the PDF or HTML visual book
* **PDF:** Open `book/agent-skills-handbook.pdf` directly in any PDF viewer.
* **Interactive HTML:** Run a local preview server and open http://127.0.0.1:8000:
```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory book
```

---

## How to Use the `skillops` CLI & Bundled Skills

### Validate all skills (spec compliance + security scan)
```bash
skillops validate skills/
```

### Inspect progressive-disclosure token budget
```bash
skillops inspect skills/release-notes-gen
```

### Test skill trigger routing (positive & negative prompts)
```bash
skillops route "Review this PR git diff before merging" --skills-dir skills
skillops route "/db-migration-guard inspect migration.sql" --skills-dir skills
skillops route "Write a poem about coffee" --skills-dir skills
```

### Run any bundled skill's deterministic helper script
```bash
# 1. PR Reviewer (exits 1 when blockers are found)
skillops run skills/pr-reviewer -- examples/sample_pr.diff

# 2. DB Migration Guard (unsafe exits 1, safe exits 0)
skillops run skills/db-migration-guard -- examples/sample_migration_unsafe.sql
skillops run skills/db-migration-guard -- examples/sample_migration_safe.sql

# 3. Release Notes Generator
skillops run skills/release-notes-gen -- examples/sample_commits.txt --version v1.0.0
```

### Create your own skill from scratch & package it for GitHub / marketplaces
```bash
# 1. Scaffold a new skill
skillops init api-contract-check --dir skills

# 2. Validate it
skillops validate skills/api-contract-check

# 3. Package marketplace JSON manifest + install snippet
skillops package skills/api-contract-check --out dist
```

---

## Using These Skills Directly in Your AI Coding Agent

These skills follow the open cross-agent `SKILL.md` layout (works with Claude Code, Codex, Cursor, Gemini CLI, and Antigravity):

```bash
# Install a single skill using the open skills CLI
npx skills add mshayeb/agent_skillops --skill pr-reviewer

# Or copy any folder under skills/ into your project's or global skills directory:
cp -r skills/pr-reviewer ~/.agents/skills/
```

---

## License
MIT — Copyright (c) 2026 Mohammed Alshayeb (<mshayeb@gmail.com>). See [LICENSE](LICENSE).
