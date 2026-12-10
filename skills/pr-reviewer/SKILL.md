---
name: pr-reviewer
description: "Audit a pull request git diff for leaked secrets, debug leftovers, risky changes, and missing tests. Use when the user asks to review a PR, inspect a git diff, or check changes before merging. Don't use for writing new features or formatting prose."
version: 1.0.0
license: MIT
triggers:
  - pull request
  - pr review
  - git diff
  - review diff
---

# PR Diff Reviewer

## Goal
Run deterministic static checks on a unified diff before writing concise, high-signal review feedback.

## Procedure
1. Run the bundled diff analyzer:
   ```bash
   python3 scripts/analyze_diff.py <path-to-diff>
   ```
2. Review the JSON findings (`blockers`, `warnings`, `risk_score`, `files_changed`).
3. Cross-check blockers against [references/review-checklist.md](references/review-checklist.md).
4. Present findings grouped by **Blockers**, **Warnings**, and **Merge Recommendation** (`APPROVE`, `COMMENT`, or `REQUEST_CHANGES`).

## Guardrails
- Never approve a diff with a detected hardcoded secret or credential (`BLKR-SECRET`).
- Do not comment on style preferences that a formatter handles automatically.
- Always cite the exact filename and diff line for every finding.
