"""BriefReady 2.1 planning helpers: issue distinction, tasks, tech stack, and roadmap."""

from __future__ import annotations

import re
from typing import Optional

from .models import (
    ConflictItem,
    DevelopmentTask,
    RequirementItem,
    RoadmapPhase,
    TechRecommendation,
)


def detect_conflicts(
    text: str,
    confirmed: list[RequirementItem],
    unclear: list[RequirementItem],
    has_delivery_date: bool,
    direct_contradictions: Optional[list[tuple[str, str]]] = None,
) -> list[ConflictItem]:
    """Classify true contradictions, scope tensions, and missing operational clarifications separately."""
    issues: list[ConflictItem] = []
    lower = text.lower()

    positive_titles = {c.title.lower() for c in confirmed if not c.is_exclusion}
    excluded_titles = {c.title.lower() for c in confirmed if c.is_exclusion}

    def add_issue(
        title: str,
        severity: str,
        issue_type: str,
        description: str,
        reason: str,
        evidence: str,
    ) -> None:
        issues.append(
            ConflictItem(
                id=f"issue-{len(issues) + 1}",
                title=title,
                severity=severity,  # type: ignore[arg-type]
                issue_type=issue_type,  # type: ignore[arg-type]
                description=description,
                reason=reason,
                evidence=evidence,
            )
        )

    # 1. TRUE CONTRADICTIONS: same feature explicitly included AND excluded
    for feature_label, ev in (direct_contradictions or []):
        add_issue(
            title=f"Contradictory requirement: {feature_label}",
            severity="high",
            issue_type="contradiction",
            description=(
                f"{feature_label} is both explicitly requested and explicitly excluded in the same brief. "
                "Confirm whether this feature is in scope or out of scope before estimation."
            ),
            reason="Detected opposing positive and negative clauses referencing the exact same capability.",
            evidence=ev,
        )

    # 2. TRUE CONTRADICTION: "no backend / static only" combined with stateful features
    static_no_backend = re.search(
        r"\b(?:static\s+(?:only|website|site)|no\s+backend|without\s+(?:a\s+)?backend|no\s+database|no\s+server)\b",
        lower,
    )
    stateful = [
        t for t in positive_titles
        if any(k in t for k in ("authentication", "payment", "booking", "admin panel", "chat", "shopping cart"))
    ]
    if static_no_backend and stateful:
        add_issue(
            title="Static / no-backend constraint vs. stateful features",
            severity="high",
            issue_type="contradiction",
            description=(
                f"The brief asks for a static / no-backend build alongside stateful feature(s) ({', '.join(stateful)}), "
                "which typically require server-side logic or managed cloud services."
            ),
            reason="A purely static site cannot natively execute authentication, persistent bookings, or order processing without backend infrastructure.",
            evidence=f"\"{static_no_backend.group(0)}\" + {', '.join(stateful)}",
        )

    # 3. MISSING CLARIFICATION (NOT a contradiction!): E-commerce without online payment
    if any("e-commerce" in t for t in positive_titles) and any("payment" in t for t in excluded_titles):
        add_issue(
            title="Offline payment / order completion method needed",
            severity="medium",
            issue_type="missing_clarification",
            description=(
                "Excluding online payment from an e-commerce site is valid scope (not a contradiction). "
                "Clarify how customers will complete orders (e.g., cash on delivery, invoice, quote request, or manual bank transfer)."
            ),
            reason="Online payment is explicitly excluded, leaving the alternative order-settlement workflow unspecified.",
            evidence="e-commerce website + excluded online payment",
        )

    # 4. SCOPE TENSION: "Simple"/"basic"/"minimal" scope wording paired with multiple complex features
    # Do not match visual-design adjectives (e.g., "minimal design", "minimalist") as scope reduction.
    complex_features = [
        t for t in positive_titles
        if any(k in t for k in ("payment", "authentication", "admin panel", "booking", "chat", "multi-language"))
    ]
    scope_word_match = re.search(
        r"\b(?:simple|basic|minimal(?!\s+(?:design|layout|style|ui|ux|aesthetic|look|backgrounds?|typography)))\b",
        lower,
    )
    if scope_word_match and len(complex_features) >= 2:
        matched_word = scope_word_match.group(0)
        add_issue(
            title=f'"{matched_word.capitalize()}" wording vs. multi-feature scope',
            severity="medium",
            issue_type="scope_tension",
            description=(
                f'The brief uses the wording "{matched_word}" while requesting multiple stateful features '
                f"({', '.join(complex_features)}). Align MVP scope to avoid expectation gaps."
            ),
            reason="Multi-feature authentication, payments, or admin workflows add significant engineering and QA effort.",
            evidence=f'"{matched_word}" paired with multiple stateful features',
        )

    # 5. SCOPE TENSION: Urgency keyword paired with missing concrete deadline
    if any(u.category == "timeline" for u in unclear) and not has_delivery_date:
        add_issue(
            title="Urgent timeline wording without a target date",
            severity="high",
            issue_type="scope_tension",
            description="Urgent wording (e.g., \"quickly\" or \"ASAP\") is used without a measurable deadline or launch window.",
            reason="Without a concrete date, urgency cannot be translated into milestones or staffing commitments.",
            evidence="Urgent timeline wording with no calendar date",
        )

    # 6. MISSING CLARIFICATION: Mobile app without platform specification
    if any("mobile application" in t for t in positive_titles) and not any("platform" in t for t in positive_titles):
        add_issue(
            title="Mobile app target platform unspecified",
            severity="medium",
            issue_type="missing_clarification",
            description="It is not yet stated whether the mobile app targets iOS, Android, or both.",
            reason="Platform choice determines framework selection, testing devices, and app-store submission steps.",
            evidence="mobile application (no iOS/Android specified)",
        )

    return issues


def generate_development_tasks(
    project_type: str,
    confirmed: list[RequirementItem],
    missing: list[RequirementItem],
) -> list[DevelopmentTask]:
    """Generate actionable tasks with strict Explicit vs Inferred vs Pending provenance.

    Inferred tasks are NEVER marked as confirmed client requirements.
    """
    tasks: list[DevelopmentTask] = []

    def add(
        title: str,
        phase: str,
        category: str,
        priority: str,
        classification: str,
        reason: str,
        depends_on: list[str],
        status: str,
    ) -> None:
        # Hard safety guarantee: inferred/pending tasks can never be marked confirmed
        safe_status = status if classification == "explicit" else "to_be_confirmed"
        tasks.append(
            DevelopmentTask(
                id=f"task-{len(tasks) + 1}",
                title=title,
                phase=phase,
                category=category,
                priority=priority,  # type: ignore[arg-type]
                classification=classification,  # type: ignore[arg-type]
                reason=reason,
                depends_on=depends_on,
                status=safe_status,  # type: ignore[arg-type]
            )
        )

    # Phase 1: Discovery & Scope (Pending client answers)
    if missing:
        add(
            title="Resolve missing brief requirements & open client questions",
            phase="Phase 1: Discovery & Scope",
            category="Product",
            priority="high",
            classification="pending",
            reason=f"{len(missing)} critical brief detail(s) are missing and must be confirmed before development.",
            depends_on=[],
            status="to_be_confirmed",
        )

    # Phase 2: UX & Design (Inferred engineering practice — NOT an explicit client ask)
    add(
        title=f"Produce wireframes & information architecture for {project_type.lower()}",
        phase="Phase 2: UX & Design",
        category="Design",
        priority="high",
        classification="inferred",
        reason="Inferred standard design step derived from the requested deliverable; not explicitly listed by the client.",
        depends_on=["Phase 1: Discovery & Scope"] if missing else [],
        status="to_be_confirmed",
    )

    # Phase 3: Core Build (Explicit tasks derived directly from client statements; never excluded items!)
    build_deps = ["Phase 2: UX & Design"]
    for item in confirmed:
        if item.is_exclusion or item.classification != "explicit":
            continue
        if item.category == "project_type":
            add(
                title=f"Build core {item.title.replace(' requested', '').lower()} foundation",
                phase="Phase 3: Core Build",
                category="Engineering",
                priority="high",
                classification="explicit",
                reason=f"Explicitly requested by the client (Evidence: \"{item.evidence}\").",
                depends_on=build_deps,
                status="confirmed",
            )
        elif item.category == "functionality":
            add(
                title=f"Implement {item.title.lower()}",
                phase="Phase 3: Core Build",
                category="Engineering",
                priority="high",
                classification="explicit",
                reason=f"Explicitly requested feature (Evidence: \"{item.evidence}\").",
                depends_on=build_deps,
                status="confirmed",
            )
        elif item.title.endswith("pages specified"):
            add(
                title=f"Build specified page structure ({item.evidence})",
                phase="Phase 3: Core Build",
                category="Frontend",
                priority="medium",
                classification="explicit",
                reason=f"Explicit page count provided by client (Evidence: \"{item.evidence}\").",
                depends_on=build_deps,
                status="confirmed",
            )

    # Phase 4: QA & Launch (Inferred engineering steps)
    add(
        title="Responsive QA, cross-browser checks, and stakeholder review",
        phase="Phase 4: QA & Launch",
        category="QA",
        priority="high",
        classification="inferred",
        reason="Inferred quality-assurance step recommended prior to release.",
        depends_on=["Phase 3: Core Build"],
        status="to_be_confirmed",
    )
    add(
        title="Production deployment & acceptance sign-off",
        phase="Phase 4: QA & Launch",
        category="DevOps",
        priority="medium",
        classification="pending",
        reason="Deployment target and acceptance criteria must be confirmed with the client.",
        depends_on=["Phase 4: QA & Launch (QA review)"],
        status="to_be_confirmed",
    )

    return tasks


def generate_tech_recommendations(
    project_type: str,
    confirmed: list[RequirementItem],
) -> list[TechRecommendation]:
    """Suggest practical, baseline technology choices labeled clearly as recommendations."""
    recs: list[TechRecommendation] = []
    lower_type = project_type.lower()
    positive_titles = {c.title.lower() for c in confirmed if not c.is_exclusion}

    if "mobile" in lower_type:
        recs.append(
            TechRecommendation(
                layer="Mobile Framework",
                technology="React Native or Flutter",
                rationale="Cross-platform codebase reduces delivery effort if both iOS and Android are later confirmed.",
            )
        )
    else:
        recs.append(
            TechRecommendation(
                layer="Frontend",
                technology="React + TypeScript + Tailwind CSS",
                rationale="Fast, maintainable component architecture suitable for responsive web interfaces.",
            )
        )

    if any(k in t for t in positive_titles for k in ("authentication", "payment", "booking", "admin panel", "chat", "e-commerce")):
        recs.append(
            TechRecommendation(
                layer="Backend API",
                technology="FastAPI (Python) or Node.js",
                rationale="Provides typed API validation for stateful features, workflows, and integrations.",
            )
        )
        recs.append(
            TechRecommendation(
                layer="Database",
                technology="PostgreSQL (or SQLite for MVP)",
                rationale="Reliable relational storage for users, orders, records, and audit trails.",
            )
        )

    if any("payment" in t for t in positive_titles):
        recs.append(
            TechRecommendation(
                layer="Payments",
                technology="Stripe / Razorpay (Hosted Checkout)",
                rationale="Reduces PCI compliance burden compared to handling card inputs directly.",
            )
        )

    if any("contact form" in t for t in positive_titles):
        recs.append(
            TechRecommendation(
                layer="Form Handling",
                technology="Server-validated endpoint + transactional email",
                rationale="Ensures reliable lead delivery with spam protection and input validation.",
            )
        )

    recs.append(
        TechRecommendation(
            layer="Hosting & CI/CD",
            technology="Vercel / Netlify (UI) + Render / Railway (API)",
            rationale="Simple preview deployments and fast iteration for early-stage projects.",
        )
    )
    return recs


def generate_roadmap(
    tasks: list[DevelopmentTask],
    has_delivery_date: bool,
    delivery_date: str,
) -> list[RoadmapPhase]:
    """Group generated tasks into the 4-stage roadmap with explicit dependencies and no invented deadlines."""
    phase_meta = [
        (
            "Phase 1: Discovery & Scope",
            "Confirm missing details, resolve ambiguities, and lock v1 scope.",
            "Timeline: To be confirmed.",
            [],
        ),
        (
            "Phase 2: UX & Design",
            "Create user flows, wireframes, and visual direction once style is agreed.",
            "Timeline: To be confirmed.",
            ["Phase 1: Discovery & Scope"],
        ),
        (
            "Phase 3: Core Build",
            "Implement explicitly confirmed deliverables and core application logic.",
            "Timeline: To be confirmed.",
            ["Phase 2: UX & Design"],
        ),
        (
            "Phase 4: QA & Launch",
            "Verify against acceptance criteria, deploy, and hand over.",
            f"Target date: {delivery_date}" if has_delivery_date else "Timeline: To be confirmed.",
            ["Phase 3: Core Build"],
        ),
    ]

    phases: list[RoadmapPhase] = []
    for idx, (name, goal, timing, deps) in enumerate(phase_meta, start=1):
        phase_tasks = [t.title for t in tasks if t.phase == name]
        if not phase_tasks:
            phase_tasks = ["Align requirements and confirm scope before starting this phase."]
        phases.append(
            RoadmapPhase(
                id=f"phase-{idx}",
                name=name,
                goal=goal,
                timing_label=timing,
                dependencies=deps,
                deliverables=phase_tasks,
                task_count=len([t for t in tasks if t.phase == name]),
            )
        )
    return phases


def optional_llm_status() -> dict[str, Optional[str] | bool]:
    """Report optional server-side LLM provider configuration (never required)."""
    import os

    provider = os.getenv("BRIEFREADY_LLM_PROVIDER", "").strip()
    api_key_present = bool(os.getenv("BRIEFREADY_LLM_API_KEY", "").strip())
    return {
        "enabled": bool(provider and api_key_present),
        "provider": provider if provider else "rule_based_nlp",
        "mode": "hybrid" if (provider and api_key_present) else "deterministic_baseline",
    }
