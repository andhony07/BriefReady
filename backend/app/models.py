"""Pydantic data models for the BriefReady 2.0 analysis API."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


RequirementStatus = Literal["confirmed", "unclear", "missing"]
RequirementClassification = Literal["explicit", "inferred", "pending", "excluded"]
QuestionPriority = Literal["high", "medium", "low"]
DeliverableStatus = Literal["confirmed", "to_be_confirmed"]
ConflictSeverity = Literal["high", "medium", "low"]
IssueType = Literal["contradiction", "scope_tension", "missing_clarification"]
AnalysisMode = Literal["rule_based", "hybrid", "ai"]
EnrichmentCategory = Literal[
    "ambiguity",
    "missing_information",
    "requirement_relationship",
    "scope_conflict",
    "clarification_question",
    "planning_suggestion",
    "disagreement",
]


class EnrichmentFinding(BaseModel):
    """Compact, evidence-backed AI enrichment finding for hybrid analysis."""

    category: EnrichmentCategory
    title: str = Field(..., min_length=3, max_length=120)
    description: str = Field(..., min_length=5, max_length=400)
    evidence: str = Field(..., min_length=2, max_length=300)
    explanation: str = Field(..., min_length=5, max_length=400)
    suggested_question: Optional[str] = Field(default=None, max_length=240)
    confidence: int = Field(default=75, ge=0, le=100)
    related_baseline_title: Optional[str] = Field(default=None, max_length=120)


class HybridEnrichmentPayload(BaseModel):
    """Strict compact schema returned by AI during hybrid enrichment only."""

    findings: list[EnrichmentFinding] = Field(default_factory=list, max_length=12)


class RejectedFinding(BaseModel):
    """AI finding rejected by BriefReady deterministic guardrails."""

    title: str
    category: str
    evidence: Optional[str] = None
    reason: str


class EngineMetadata(BaseModel):
    """Transparent metadata describing how an analysis response was produced."""

    requested_mode: AnalysisMode = "rule_based"
    effective_mode: AnalysisMode = "rule_based"
    provider: str = "rule_based_nlp"
    model: Optional[str] = None
    fallback_used: bool = False
    provider_fallback_used: bool = False
    fallback_reason: Optional[str] = None
    evidence_verified_count: int = Field(default=0, ge=0)
    evidence_rejected_count: int = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)
    # Phase 4 additive hybrid enrichment metadata
    enrichment_attempted: bool = False
    enrichment_succeeded: bool = False
    enrichment_accepted_count: int = Field(default=0, ge=0)
    enrichment_rejected_count: int = Field(default=0, ge=0)
    disagreements_count: int = Field(default=0, ge=0)
    deadline_seconds: Optional[float] = None


class AnalyzeRequest(BaseModel):
    """Incoming project request payload."""

    request_text: str = Field(
        ...,
        description="Informal client project request text to analyse.",
        max_length=20000,
    )
    source_filename: Optional[str] = Field(
        default=None,
        description="Optional original filename when extracted from an uploaded document.",
    )
    save_to_history: bool = Field(
        default=True,
        description="Persist this analysis to the local SQLite history database.",
    )
    analysis_mode: AnalysisMode = Field(
        default="rule_based",
        description="Requested analysis mode: 'rule_based' (default), 'ai', or 'hybrid'.",
    )

    @field_validator("request_text")
    @classmethod
    def validate_request_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Please enter a project request before running analysis.")
        if len(cleaned) < 8:
            raise ValueError(
                "Please provide a slightly longer request (at least 8 characters) so BriefReady can extract meaningful requirements."
            )
        words = [w for w in cleaned.split() if any(ch.isalnum() for ch in w)]
        if len(words) < 2:
            raise ValueError(
                "Please include at least two words describing what you want to build."
            )
        return cleaned


class RequirementItem(BaseModel):
    """A single classified requirement item."""

    id: str
    title: str
    description: str
    status: RequirementStatus
    classification: RequirementClassification = "explicit"
    evidence: Optional[str] = None
    explanation: str
    category: str = "general"
    suggestion: Optional[str] = None
    is_exclusion: bool = False
    confidence: int = Field(default=90, ge=0, le=100)
    confidence_reason: str = "Directly matched against explicit requirement patterns."


class ConflictItem(BaseModel):
    """Distinguishes true contradictions, scope tensions, and missing operational clarifications."""

    id: str
    title: str
    severity: ConflictSeverity
    issue_type: IssueType = "scope_tension"
    description: str
    reason: str = ""
    evidence: str


class DevelopmentTask(BaseModel):
    """Actionable engineering task derived from analysis with explicit vs inferred provenance."""

    id: str
    title: str
    phase: str
    category: str
    priority: QuestionPriority
    classification: Literal["explicit", "inferred", "pending"] = "inferred"
    reason: str = "Derived from project scope analysis."
    depends_on: list[str] = Field(default_factory=list)
    status: DeliverableStatus


class TechRecommendation(BaseModel):
    """Advisory baseline technology suggestion."""

    layer: str
    technology: str
    rationale: str


class RoadmapPhase(BaseModel):
    """Phased delivery roadmap section without invented calendar deadlines."""

    id: str
    name: str
    goal: str
    timing_label: str
    dependencies: list[str] = Field(default_factory=list)
    deliverables: list[str]
    task_count: int = 0


class ProjectOverview(BaseModel):
    """Editable structured project brief overview."""

    title: str
    summary: str
    project_type: str
    objectives: list[str]
    confirmed_requirements: list[str]
    unclear_requirements: list[str]
    missing_information: list[str]
    constraints_and_responsibilities: list[str]
    open_decisions: list[str]
    delivery_date: str
    exclusions: list[str] = Field(default_factory=list)


class DeliverableItem(BaseModel):
    """Checklist deliverable item derived strictly from analysis."""

    id: str
    title: str
    description: str
    status: DeliverableStatus
    completed: bool = False
    evidence: Optional[str] = None
    source_category: str = "scope"


class ClientQuestion(BaseModel):
    """Prioritised clarification question for the client."""

    id: str
    question: str
    category: str
    priority: QuestionPriority
    rationale: str
    related_item_id: Optional[str] = None


class AnalysisSummary(BaseModel):
    """Aggregate counts and clarity metrics."""

    confirmed_count: int
    unclear_count: int
    missing_count: int
    exclusions_count: int
    explicit_count: int = 0
    inferred_count: int = 0
    pending_count: int = 0
    excluded_count: int = 0
    conflicts_count: int = 0
    contradictions_count: int = 0
    scope_tensions_count: int = 0
    duplicates_removed: int = 0
    total_questions: int
    high_priority_questions: int
    clarity_score: int
    clarity_label: str
    word_count: int
    character_count: int
    analysis_mode: str = "rule_based_nlp"


class AnalyzeResponse(BaseModel):
    """Full structured response returned by POST /api/analyze (backward-compatible with v1)."""

    original_request: str
    confirmed: list[RequirementItem]
    unclear: list[RequirementItem]
    missing: list[RequirementItem]
    project_overview: ProjectOverview
    deliverables: list[DeliverableItem]
    client_questions: list[ClientQuestion]
    summary: AnalysisSummary
    # BriefReady 2.0 additions (all optional/defaulted for backward compatibility)
    history_id: Optional[str] = None
    source_filename: Optional[str] = None
    conflicts: list[ConflictItem] = Field(default_factory=list)
    development_tasks: list[DevelopmentTask] = Field(default_factory=list)
    tech_recommendations: list[TechRecommendation] = Field(default_factory=list)
    roadmap: list[RoadmapPhase] = Field(default_factory=list)
    # BriefReady 3.0 Phase 2 additive contract (optional for full backward compatibility)
    engine_metadata: Optional[EngineMetadata] = None
    # BriefReady 3.0 Phase 4 additive hybrid enrichment transparency lists
    ai_suggestions: list[EnrichmentFinding] = Field(default_factory=list)
    ai_disagreements: list[EnrichmentFinding] = Field(default_factory=list)
    rejected_ai_findings: list[RejectedFinding] = Field(default_factory=list)
    # BriefReady 3.0 Phase 5 additive versioning & refinement lineage
    project_id: Optional[str] = None
    parent_analysis_id: Optional[str] = None
    analysis_version: int = 1
    refined_input: Optional[str] = None


class SampleExample(BaseModel):
    """Preset sample request exposed by GET /api/examples."""

    id: str
    label: str
    category: str
    request_text: str


class UploadExtractResponse(BaseModel):
    """Response returned by POST /api/upload."""

    filename: str
    file_type: str
    character_count: int
    word_count: int
    extracted_text: str


class HistoryListItem(BaseModel):
    """Summary metadata row for GET /api/history."""

    id: str
    project_id: Optional[str] = None
    parent_analysis_id: Optional[str] = None
    analysis_version: int = 1
    created_at: str
    updated_at: str
    title: str
    project_type: str
    request_preview: str
    source_filename: Optional[str] = None
    clarity_score: int
    confirmed_count: int
    unclear_count: int
    missing_count: int
    requested_mode: str = "rule_based"
    effective_mode: str = "rule_based"
    provider_name: str = "rule_based_nlp"
    fallback_used: bool = False
    enrichment_attempted: bool = False
    enrichment_succeeded: bool = False


class ClarificationItem(BaseModel):
    """Persistent client clarification question & optional editable answer."""

    id: str
    analysis_id: str
    project_id: str
    question_id: str
    question_text: str
    category: str
    priority: str
    rationale: str
    answer_text: Optional[str] = None
    is_answered: bool = False
    created_at: str
    updated_at: str


class ClarificationAnswerInput(BaseModel):
    """Single answer update entry."""

    question_id: str = Field(..., min_length=1, max_length=64)
    answer_text: Optional[str] = Field(default=None, max_length=2000)


class ClarificationAnswersRequest(BaseModel):
    """Batch save/update clarification answers for an analysis."""

    answers: list[ClarificationAnswerInput] = Field(..., min_length=1, max_length=100)


class RefineAnalysisRequest(BaseModel):
    """Create a new refined analysis version from original brief + explicit answers."""

    analysis_mode: AnalysisMode = "rule_based"
    answers: Optional[list[ClarificationAnswerInput]] = None


class HistoryUpdateRequest(BaseModel):
    """Editable fields persisted back to SQLite."""

    project_overview: Optional[ProjectOverview] = None
    deliverables: Optional[list[DeliverableItem]] = None


class ExportPayload(BaseModel):
    """Analysis payload sent to server-side export endpoints."""

    analysis: dict
