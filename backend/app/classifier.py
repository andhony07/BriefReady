"""Context-aware clause splitting, negation/conditional detection, and extraction helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from .rules import (
    CONDITIONAL_CUES,
    NEGATION_CUES,
    WORD_TO_NUM,
)


@dataclass(frozen=True)
class TextClause:
    text: str
    start: int
    end: int
    is_negated: bool
    is_conditional: bool


_CLAUSE_SPLIT_RE = re.compile(
    r"(?:(?<=[.!?;\n])\s+|,\s*(?=(?:but|however|although|yet|except|without|and\s+(?:do\s+not|don'?t|no\s+|skip\b|exclude\b|avoid\b))\b)|\s+(?:but|however|although|yet|except)\s+|\s+and\s+(?=(?:skip|exclude|avoid|do\s+not|don'?t)\b))",
    re.IGNORECASE,
)

_NEGATION_RE = re.compile("|".join(f"(?:{p})" for p in NEGATION_CUES), re.IGNORECASE)
_CONDITIONAL_RE = re.compile("|".join(f"(?:{p})" for p in CONDITIONAL_CUES), re.IGNORECASE)


def split_clauses(text: str) -> list[TextClause]:
    """Split raw request text into context-preserving clauses."""
    clauses: list[TextClause] = []
    last_idx = 0

    for match in _CLAUSE_SPLIT_RE.finditer(text):
        segment = text[last_idx : match.start()].strip()
        if segment:
            seg_start = text.find(segment, last_idx)
            seg_end = seg_start + len(segment)
            clauses.append(
                TextClause(
                    text=segment,
                    start=seg_start,
                    end=seg_end,
                    is_negated=bool(_NEGATION_RE.search(segment)),
                    is_conditional=bool(_CONDITIONAL_RE.search(segment)),
                )
            )
        last_idx = match.end()

    tail = text[last_idx:].strip()
    if tail:
        seg_start = text.find(tail, last_idx)
        seg_end = seg_start + len(tail)
        clauses.append(
            TextClause(
                text=tail,
                start=seg_start,
                end=seg_end,
                is_negated=bool(_NEGATION_RE.search(tail)),
                is_conditional=bool(_CONDITIONAL_RE.search(tail)),
            )
        )

    if not clauses and text.strip():
        cleaned = text.strip()
        clauses.append(
            TextClause(
                text=cleaned,
                start=0,
                end=len(cleaned),
                is_negated=bool(_NEGATION_RE.search(cleaned)),
                is_conditional=bool(_CONDITIONAL_RE.search(cleaned)),
            )
        )

    return clauses


def is_span_negated(clause: TextClause, match_start_in_clause: int) -> bool:
    """Determine whether a match inside a clause falls directly under a negation cue."""
    if not clause.is_negated:
        return False

    prefix = clause.text[:match_start_in_clause]
    suffix = clause.text[match_start_in_clause:]

    # Find the closest negation cue before the match.
    matches = list(_NEGATION_RE.finditer(prefix))
    if matches:
        last_neg = matches[-1]
        neg_word = last_neg.group(0).lower()
        between = prefix[last_neg.end() :]

        # Hard positive introducers always break negation scope
        hard_breakers = re.search(
            r"(?:;|\bincluding\b|\bwith\b|\bplus\b|\band\s+(?:add|include|build|support)\b)",
            between,
            re.IGNORECASE,
        )
        if not hard_breakers:
            # Explicit list exclusions ("Exclude A, B, and C." / "without A or B") propagate across commas
            is_list_exclusion = any(
                k in neg_word for k in ("exclude", "without", "avoid", "skip", "do not include", "don't include")
            )
            if is_list_exclusion and len(between.split()) <= 12:
                return True
            if "," not in between and len(between.split()) <= 5:
                return True

    # Trailing negation cue (e.g., "online payment is not required")
    trailing_neg = re.search(
        r"^[^,;]{0,25}\b(?:is\s+not|are\s+not|not\s+needed|not\s+required|not\s+included|out\s+of\s+scope)\b",
        suffix,
        re.IGNORECASE,
    )
    if trailing_neg:
        return True

    return False


def is_span_conditional(clause: TextClause, match_start_in_clause: int) -> bool:
    """Determine whether a match inside a clause is locally framed as conditional/tentative."""
    if not clause.is_conditional:
        return False

    # If the clause starts with a conditional cue and has no contrasting positive list before it
    prefix = clause.text[:match_start_in_clause]
    local_window = clause.text[max(0, match_start_in_clause - 45) : min(len(clause.text), match_start_in_clause + 55)]

    # Check closest conditional cue within a tight local window around the feature
    if _CONDITIONAL_RE.search(local_window):
        # Ensure we didn't jump backward across a list item boundary from a later "and maybe ..."
        after_match = clause.text[match_start_in_clause:]
        leading_cond = _CONDITIONAL_RE.search(prefix[max(0, len(prefix) - 45) :])
        if leading_cond:
            return True
        trailing_cond = re.search(
            r"^\s*\w+(?:\s+\w+){0,3}\s+(?:later|optional|maybe|if\s+(?:possible|needed|time|budget)|in\s+phase\s*2)\b",
            after_match,
            re.IGNORECASE,
        )
        if trailing_cond:
            return True
    return False


def clean_evidence(text: str) -> str:
    """Preserve exact user wording while trimming stray outer punctuation/whitespace."""
    return text.strip().strip(".,;:")


def parse_page_count(evidence: str) -> Optional[int]:
    """Extract an integer page count from a matched phrase like 'three-page' or '5 pages'."""
    lower = evidence.lower()
    digit_match = re.search(r"\d{1,3}", lower)
    if digit_match:
        return int(digit_match.group(0))
    for word, number in WORD_TO_NUM.items():
        if re.search(rf"\b{word}\b", lower):
            return number
    return None
