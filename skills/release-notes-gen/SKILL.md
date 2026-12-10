---
name: release-notes-gen
description: "Generate structured Markdown release notes and changelogs from Conventional Commits logs. Use when preparing a GitHub release, summarizing commits since the last tag, or writing a changelog. Don't use for reviewing pull request diffs or linting SQL migrations."
version: 1.0.0
license: MIT
triggers:
  - release notes
  - changelog
  - github release
  - conventional commits
---

# Release Notes Generator

## Goal
Turn raw commit history into clean, categorized Markdown release notes using deterministic parsing and a consistent template.

## Procedure
1. Run the bundled release notes generator against a commit log file:
   ```bash
   python3 scripts/generate_notes.py <commits.txt> --version v1.2.0
   ```
2. Verify that **Breaking Changes** appear first, followed by **Features**, **Fixes**, and **Performance**.
3. Cross-check commit prefixes against [references/conventional-commits.md](references/conventional-commits.md) if any commits land in `Other`.
4. Use [assets/release-template.md](assets/release-template.md) as the formatting contract.

## Guardrails
- Never invent features or bug fixes that are not backed by an actual commit line.
- Always surface breaking changes (`!:` or `BREAKING CHANGE:`) prominently at the top of the release.
- Exclude noise commits (`chore`, `ci`, `style`) from user-facing highlights unless explicitly requested.
