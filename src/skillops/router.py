"""Progressive-disclosure skill discovery and deterministic trigger routing."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .parser import SkillDocument, parse_skill_dir

STOPWORDS = {
    "a", "about", "after", "all", "also", "an", "and", "any", "are", "as", "at",
    "be", "before", "by", "can", "do", "during", "for", "from", "get", "how",
    "i", "if", "in", "into", "is", "it", "just", "make", "me", "more", "my",
    "new", "not", "of", "on", "only", "or", "our", "over", "please", "run",
    "should", "since", "some", "that", "the", "this", "to", "under", "use",
    "user", "using", "want", "when", "with", "within", "without", "you", "your",
}

SILENT_E_BASES = {
    "analyz", "creat", "generat", "merg", "packag", "pars", "prepar",
    "summariz", "updat", "validat", "writ",
}

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_-]*")


def _stem(word: str) -> str:
    """Normalize common English inflections to a single clean canonical stem."""
    if len(word) <= 3:
        return word
    if word.endswith("ing") and len(word) > 5:
        base = word[:-3]
        if base in SILENT_E_BASES:
            return base + "e"
        if len(base) >= 3 and base[-1] == base[-2]:
            return base[:-1]
        return base
    if word.endswith("er") and len(word) > 5:
        base = word[:-2]
        if base in {"review", "lint", "check", "build"}:
            return base
        if base == "pars":
            return "parse"
    if word.endswith("s") and not word.endswith(("ss", "us", "is")) and len(word) > 3:
        return word[:-1]
    return word


def _tokenize(text: str) -> set[str]:
    raw_tokens = TOKEN_RE.findall(text.lower())
    expanded: set[str] = set()
    for tok in raw_tokens:
        parts = [p for p in re.split(r"[-_]", tok) if p]
        candidates = parts if len(parts) > 1 else [tok]
        for candidate in candidates:
            if len(candidate) <= 1 or candidate in STOPWORDS:
                continue
            stemmed = _stem(candidate)
            if len(stemmed) > 1 and stemmed not in STOPWORDS:
                expanded.add(stemmed)
    return expanded


@dataclass
class RouteMatch:
    skill: SkillDocument
    score: float
    matched_terms: list[str] = field(default_factory=list)
    explicit: bool = False


def discover_skills(skills_root: Path | str) -> list[SkillDocument]:
    """Discover all valid skill folders under a root directory (metadata-first stage)."""
    root = Path(skills_root)
    if not root.is_dir():
        return []

    skills: list[SkillDocument] = []
    for child in sorted(root.iterdir()):
        if child.is_dir() and (child / "SKILL.md").is_file():
            skills.append(parse_skill_dir(child))
    return skills


def route_prompt(
    prompt: str,
    skills: list[SkillDocument],
    threshold: float = 0.25,
) -> list[RouteMatch]:
    """Match a user prompt against skill metadata (name + description + negative triggers).

    Supports both explicit `/skill-name` invocation and automatic intent matching.
    """
    prompt_lower = prompt.lower()
    prompt_tokens = _tokenize(prompt)
    matches: list[RouteMatch] = []

    for skill in skills:
        # 1. Explicit slash invocation always wins (e.g. "/pr-reviewer check this")
        if f"/{skill.name.lower()}" in prompt_lower:
            matches.append(
                RouteMatch(skill=skill, score=1.0, matched_terms=[f"/{skill.name}"], explicit=True)
            )
            continue

        # Split description into positive vs negative clauses ("Don't use for ...")
        desc_parts = re.split(r"(?:don't|do not)\s+use\s+(?:for|when)", skill.description, flags=re.IGNORECASE)
        positive_desc = desc_parts[0]
        negative_desc = desc_parts[1] if len(desc_parts) > 1 else ""

        name_tokens = _tokenize(skill.name)
        desc_tokens = _tokenize(positive_desc)
        neg_tokens = _tokenize(negative_desc)

        triggers_raw = skill.frontmatter.get("triggers", [])
        trigger_tokens: set[str] = set()
        if isinstance(triggers_raw, list):
            for item in triggers_raw:
                trigger_tokens |= _tokenize(item)
        elif isinstance(triggers_raw, str):
            trigger_tokens |= _tokenize(triggers_raw)

        # Calculate weighted overlap
        name_hits = prompt_tokens & name_tokens
        trigger_hits = prompt_tokens & trigger_tokens
        desc_hits = prompt_tokens & desc_tokens
        neg_hits = (prompt_tokens & neg_tokens) - name_hits - trigger_hits

        all_hits = sorted(name_hits | trigger_hits | desc_hits)
        if not all_hits:
            continue

        # Score balances recall of prompt intent with keyword specificity
        weighted = (len(name_hits) * 2.2) + (len(trigger_hits) * 1.8) + (len(desc_hits) * 1.0)
        penalty = len(neg_hits) * 1.6
        raw_score = max(0.0, weighted - penalty) / max(3.0, len(prompt_tokens) * 1.1)
        score = round(min(0.99, raw_score), 3)

        if score >= threshold:
            matches.append(RouteMatch(skill=skill, score=score, matched_terms=all_hits, explicit=False))

    matches.sort(key=lambda m: (m.explicit, m.score), reverse=True)
    return matches
