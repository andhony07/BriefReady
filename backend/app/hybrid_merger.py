"""Authoritative hybrid enrichment merger & validator for BriefReady 3.0 (Phase 4).

The deterministic baseline is ALWAYS authoritative:
- AI never overwrites explicit or excluded deterministic items.
- Every finding must carry a verbatim quote from `original_request`.
- Claims must align with their quoted evidence (unrelated quotes are rejected).
- Duplicate findings are dropped cleanly.
- Disagreements preserve the deterministic finding and record the AI concern.
- Rejected findings are returned transparently with explicit reasons.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .guardrails import is_verbatim_evidence, _tokenize_content, _ALIGN_SYNONYMS
from .models import (
    AnalyzeResponse,
    ClientQuestion,
    ConflictItem,
    EnrichmentFinding,
    HybridEnrichmentPayload,
    RejectedFinding,
    RequirementItem,
)

# Patterns that indicate an AI finding tries to invent a hard client commitment
_INVENTED_COMMITMENT_RE = re.compile(
    r"\b(?:confirmed\s+deadline|guaranteed\s+launch|approved\s+budget|agreed\s+price|"
    r"will\s+pay\s+\$|committed\s+to\s+deliver\s+by|client\s+decided\s+to\s+use)\b",
    re.IGNORECASE,
)


@dataclass
class HybridMergeResult:
    response: AnalyzeResponse
    accepted_count: int
    rejected_count: int
    disagreements_count: int


def build_compact_baseline(baseline: AnalyzeResponse) -> dict:
    """Create a token-efficient representation of the deterministic baseline for AI."""
    return {
        "project_type": baseline.project_overview.project_type,
        "explicit": [c.title for c in baseline.confirmed if c.classification == "explicit"],
        "excluded": [c.title for c in baseline.confirmed if c.is_exclusion or c.classification == "excluded"],
        "unclear": [u.title for u in baseline.unclear],
        "missing": [m.title for m in baseline.missing],
        "conflicts": [{"title": c.title, "type": c.issue_type} for c in baseline.conflicts],
        "delivery_date": baseline.project_overview.delivery_date,
    }


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", text.lower())).strip()


def _is_semantically_aligned(finding: EnrichmentFinding) -> bool:
    """Verify the quoted evidence actually relates to the AI finding."""
    # For missing_information / clarification_question / planning_suggestion,
    # the evidence is legitimately a related present phrase in the brief.
    if finding.category in ("missing_information", "clarification_question", "planning_suggestion"):
        return len(finding.evidence.strip()) >= 3

    claim_tokens = _tokenize_content(f"{finding.title} {finding.description}")
    ev_tokens = _tokenize_content(finding.evidence)
    ev_raw = set(re.findall(r"[a-z0-9-]+", finding.evidence.lower()))
    expanded_ev = set(ev_tokens) | ev_raw

    if not claim_tokens:
        return False

    for token in claim_tokens:
        if token in expanded_ev:
            return True
        if any(len(et) >= 4 and (token.startswith(et[:4]) or et.startswith(token[:4])) for et in expanded_ev):
            return True
        syn_group = _ALIGN_SYNONYMS.get(token)
        if syn_group and (syn_group & expanded_ev):
            return True
    return False


def merge_enrichment(
    baseline: AnalyzeResponse,
    enrichment: HybridEnrichmentPayload,
    original_request: str,
) -> HybridMergeResult:
    """Validate and merge compact AI enrichment findings into the deterministic baseline."""
    merged = baseline.model_copy(deep=True)
    accepted: list[EnrichmentFinding] = []
    disagreements: list[EnrichmentFinding] = []
    rejected: list[RejectedFinding] = []

    # Build deduplication sets from the authoritative deterministic baseline
    existing_titles: set[str] = set()
    for item in (*merged.confirmed, *merged.unclear, *merged.missing):
        existing_titles.add(_norm(item.title))
    for conflict in merged.conflicts:
        existing_titles.add(_norm(conflict.title))
    existing_questions = {_norm(q.question) for q in merged.client_questions}

    det_excluded_keywords = {
        re.sub(r"^exclusion:\s*", "", b.title.lower()).strip()
        for b in merged.confirmed
        if b.is_exclusion or b.classification == "excluded"
    }

    for finding in enrichment.findings:
        # 1. Verbatim evidence check
        if not is_verbatim_evidence(finding.evidence, original_request):
            rejected.append(
                RejectedFinding(
                    title=finding.title,
                    category=finding.category,
                    evidence=finding.evidence,
                    reason="Evidence quote does not exist verbatim in the original brief.",
                )
            )
            continue

        # 2. Reject invented hard client commitments
        if _INVENTED_COMMITMENT_RE.search(f"{finding.title} {finding.description}"):
            rejected.append(
                RejectedFinding(
                    title=finding.title,
                    category=finding.category,
                    evidence=finding.evidence,
                    reason="Finding appears to invent an unconfirmed client commitment.",
                )
            )
            continue

        # 3. Semantic alignment check
        if not _is_semantically_aligned(finding):
            rejected.append(
                RejectedFinding(
                    title=finding.title,
                    category=finding.category,
                    evidence=finding.evidence,
                    reason="Quoted evidence does not semantically support the claimed finding.",
                )
            )
            continue

        # 4. Duplicate check
        norm_title = _norm(finding.title)
        if norm_title in existing_titles:
            rejected.append(
                RejectedFinding(
                    title=finding.title,
                    category=finding.category,
                    evidence=finding.evidence,
                    reason="Duplicate of an existing deterministic or earlier finding.",
                )
            )
            continue

        # 5. Disagreement / deterministic exclusion conflict handling
        is_explicit_disagreement = finding.category == "disagreement"
        touches_exclusion = any(
            kw and kw in finding.title.lower() and "exclusion" not in finding.title.lower()
            for kw in det_excluded_keywords
        )
        if is_explicit_disagreement or (
            touches_exclusion and finding.category not in ("clarification_question", "planning_suggestion")
        ):
            # Never overwrite deterministic finding; preserve baseline and record disagreement
            disagreements.append(finding)
            existing_titles.add(norm_title)
            if finding.suggested_question:
                q_norm = _norm(finding.suggested_question)
                if q_norm not in existing_questions:
                    merged.client_questions.append(
                        ClientQuestion(
                            id=f"q-ai-{len(merged.client_questions) + 1}",
                            question=finding.suggested_question,
                            category="AI Disagreement Review",
                            priority="high",
                            rationale=finding.explanation,
                        )
                    )
                    existing_questions.add(q_norm)
            continue

        # 6. Accept valid enrichment finding into appropriate additive collection
        existing_titles.add(norm_title)
        accepted.append(finding)

        if finding.category == "ambiguity":
            merged.unclear.append(
                RequirementItem(
                    id=f"ai-uncl-{len(merged.unclear) + 1}",
                    title=finding.title,
                    description=finding.description,
                    status="unclear",
                    classification="inferred",
                    evidence=finding.evidence,
                    explanation=f"{finding.explanation} (AI enrichment)",
                    category="ai_enrichment",
                    suggestion=finding.suggested_question or "Clarify with client.",
                    confidence=finding.confidence,
                    confidence_reason="Evidence-verified AI enrichment finding.",
                )
            )
        elif finding.category == "missing_information":
            merged.missing.append(
                RequirementItem(
                    id=f"ai-miss-{len(merged.missing) + 1}",
                    title=finding.title,
                    description=finding.description,
                    status="missing",
                    classification="pending",
                    evidence=finding.evidence,
                    explanation=f"{finding.explanation} (AI enrichment)",
                    category="ai_enrichment",
                    suggestion="To be confirmed",
                    confidence=finding.confidence,
                    confidence_reason="Evidence-verified AI gap suggestion.",
                )
            )
        elif finding.category == "scope_conflict":
            merged.conflicts.append(
                ConflictItem(
                    id=f"ai-issue-{len(merged.conflicts) + 1}",
                    title=finding.title,
                    severity="medium",
                    issue_type="scope_tension",
                    description=finding.description,
                    reason=f"{finding.explanation} (AI enrichment)",
                    evidence=finding.evidence,
                )
            )

        if finding.suggested_question:
            q_norm = _norm(finding.suggested_question)
            if q_norm not in existing_questions:
                merged.client_questions.append(
                    ClientQuestion(
                        id=f"q-ai-{len(merged.client_questions) + 1}",
                        question=finding.suggested_question,
                        category="AI Enrichment",
                        priority="medium",
                        rationale=finding.explanation,
                    )
                )
                existing_questions.add(q_norm)

    merged.ai_suggestions = accepted
    merged.ai_disagreements = disagreements
    merged.rejected_ai_findings = rejected

    # Recompute summary counts honestly without mutating explicit/excluded counts
    merged.summary.unclear_count = len(merged.unclear)
    merged.summary.missing_count = len(merged.missing)
    merged.summary.pending_count = len(merged.unclear) + len(merged.missing)
    merged.summary.conflicts_count = len(merged.conflicts)
    merged.summary.contradictions_count = sum(1 for c in merged.conflicts if c.issue_type == "contradiction")
    merged.summary.scope_tensions_count = sum(1 for c in merged.conflicts if c.issue_type == "scope_tension")
    merged.summary.total_questions = len(merged.client_questions)
    merged.summary.high_priority_questions = sum(1 for q in merged.client_questions if q.priority == "high")

    return HybridMergeResult(
        response=merged,
        accepted_count=len(accepted),
        rejected_count=len(rejected),
        disagreements_count=len(disagreements),
    )
