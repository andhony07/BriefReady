"""Core rule-based NLP analysis engine for BriefReady."""

from __future__ import annotations

import re

from .brief_generator import generate_deliverables, generate_project_overview
from .classifier import (
    clean_evidence,
    is_adversarial_or_quoted_span,
    is_span_conditional,
    is_span_negated,
    parse_page_count,
    split_clauses,
)
from .models import (
    AnalysisSummary,
    AnalyzeResponse,
    RequirementItem,
)
from .planning import (
    detect_conflicts,
    generate_development_tasks,
    generate_roadmap,
    generate_tech_recommendations,
)
from .question_generator import generate_client_questions
from .rules import (
    ACCEPTANCE_CRITERIA_PATTERNS,
    BUDGET_PATTERNS,
    CONTENT_PROVIDER_PATTERNS,
    CONTEXT_RULES,
    EXPLICIT_DATE_PATTERNS,
    FEATURE_RULES,
    MISSING_FIELD_RULES,
    PAGE_COUNT_PATTERNS,
    PLATFORM_PATTERNS,
    PROJECT_TYPE_RULES,
    SPECIFIC_AUDIENCE_PATTERNS,
    VAGUE_TERM_RULES,
)


def _compute_clarity_score(confirmed_count: int, unclear_count: int, missing_count: int) -> tuple[int, str]:
    """Compute an intuitive 0–100 brief clarity score without inventing guarantees."""
    weighted_total = confirmed_count * 1.0 + unclear_count * 0.4
    denominator = max(1.0, confirmed_count + unclear_count + missing_count)
    score = int(round((weighted_total / denominator) * 100))
    score = max(5, min(100, score))

    if score >= 80:
        return score, "Ready to Scope"
    if score >= 55:
        return score, "Needs Clarification"
    if score >= 35:
        return score, "Early Draft"
    return score, "Vague Request"


def analyze_request(request_text: str) -> AnalyzeResponse:
    """Analyse a client request and return strictly evidence-linked classifications."""
    text = request_text.strip()
    clauses = split_clauses(text)

    confirmed: list[RequirementItem] = []
    unclear: list[RequirementItem] = []
    missing: list[RequirementItem] = []

    seen_keys: set[str] = set()
    confirmed_feature_keys: set[str] = set()
    excluded_feature_keys: set[str] = set()
    direct_contradictions: list[tuple[str, str]] = []
    duplicates_during_extract = 0

    has_project_type = False
    detected_project_type = "Project"
    has_page_count = False
    has_explicit_feature = False
    has_specific_audience = False
    has_content_provider = False
    has_delivery_date = False
    detected_delivery_date = "To be confirmed."
    has_acceptance_criteria = False
    has_platform = False
    is_mobile_app = False

    def next_id(prefix: str, count: int) -> str:
        return f"{prefix}-{count + 1}"

    # 1. Extract Project / Deliverable Type
    specific_web_types = {"ecommerce_website", "portfolio_website", "landing_page", "web_app"}
    matched_type_spans: list[tuple[int, int]] = []
    for rule in PROJECT_TYPE_RULES:
        if rule.key in seen_keys:
            continue
        # Skip generic "website" if a more specific web deliverable type was already identified
        if rule.key == "website" and any(k in seen_keys for k in specific_web_types):
            continue
        for clause in clauses:
            match = re.search(rule.pattern, clause.text, re.IGNORECASE)
            if not match:
                continue
            abs_start = clause.start + match.start()
            abs_end = clause.start + match.end()

            # Skip generic "website" if a more specific site type already matched overlapping text
            if rule.key == "website" and any(
                abs_start >= s and abs_end <= e for s, e in matched_type_spans
            ):
                continue

            if is_span_negated(clause, match.start()):
                seen_keys.add(f"excl_{rule.key}")
                confirmed.append(
                    RequirementItem(
                        id=next_id("conf", len(confirmed)),
                        title=f"Exclusion: {rule.label}",
                        description=f"{rule.label} is explicitly excluded from scope.",
                        status="confirmed",
                        evidence=clean_evidence(clause.text),
                        explanation=f"The request explicitly states that {rule.label.lower()} should not be included.",
                        category=rule.category,
                        is_exclusion=True,
                    )
                )
                break

            evidence = clean_evidence(match.group(0))
            seen_keys.add(rule.key)
            matched_type_spans.append((abs_start, abs_end))

            if not has_project_type:
                has_project_type = True
                detected_project_type = rule.label
            if rule.key == "mobile_app":
                is_mobile_app = True

            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title=f"{rule.label} requested",
                    description=rule.description,
                    status="confirmed",
                    evidence=evidence,
                    explanation=rule.confirmed_explanation,
                    category=rule.category,
                )
            )
            break

    # 2. Extract Page Count
    for pattern in PAGE_COUNT_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            evidence = clean_evidence(match.group(0))
            count_num = parse_page_count(evidence)
            has_page_count = True
            seen_keys.add("page_count")
            title = f"{count_num} pages specified" if count_num else "Page count specified"
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title=title,
                    description=f"The request explicitly specifies the scope size ({evidence}).",
                    status="confirmed",
                    evidence=evidence,
                    explanation="An explicit page count is stated, though individual page names and content should still be confirmed.",
                    category="scope",
                )
            )
            break

    # 3. Extract Explicit Features / Functionality (with negation, conditional, contradiction & duplicate handling)
    for rule in FEATURE_RULES:
        clause_matches: list[tuple[str, bool, bool, str]] = []
        for clause in clauses:
            match = re.search(rule.pattern, clause.text, re.IGNORECASE)
            if not match:
                continue
            negated = is_span_negated(clause, match.start())
            conditional = is_span_conditional(clause, match.start())
            ev = clean_evidence(clause.text if negated or conditional else match.group(0))
            clause_matches.append((ev, negated, conditional, clause.text))

        if not clause_matches:
            continue

        # Count repeated mentions as deduplicated
        if len(clause_matches) > 1:
            positive_hits = [m for m in clause_matches if not m[1] and not m[2]]
            negative_hits = [m for m in clause_matches if m[1]]
            if positive_hits and negative_hits:
                direct_contradictions.append(
                    (rule.label, f"\"{positive_hits[0][0]}\" vs. \"{negative_hits[0][0]}\"")
                )
            duplicates_during_extract += max(0, len(clause_matches) - 1)

        # Pick highest-priority interpretation: if both pos & neg exist, record exclusion AND flag contradiction
        ev, negated, conditional, _ = clause_matches[0]
        has_neg = any(m[1] for m in clause_matches)
        has_pos = any(not m[1] and not m[2] for m in clause_matches)

        if has_neg and has_pos:
            pos_ev = next(m[0] for m in clause_matches if not m[1] and not m[2])
            neg_ev = next(m[0] for m in clause_matches if m[1])
            seen_keys.add(rule.key)
            confirmed_feature_keys.add(rule.key)
            excluded_feature_keys.add(rule.key)
            has_explicit_feature = True
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title=rule.label,
                    description=rule.description,
                    status="confirmed",
                    classification="explicit",
                    evidence=pos_ev,
                    explanation=f"{rule.confirmed_explanation} (Note: also excluded elsewhere — see Contradictions.)",
                    category=rule.category,
                )
            )
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title=f"Exclusion: {rule.label}",
                    description=f"{rule.label} is also explicitly excluded in another clause.",
                    status="confirmed",
                    classification="excluded",
                    evidence=neg_ev,
                    explanation=rule.exclusion_explanation or f"Explicit negation found for {rule.label.lower()}.",
                    category=rule.category,
                    is_exclusion=True,
                )
            )
            continue

        if negated:
            seen_keys.add(rule.key)
            excluded_feature_keys.add(rule.key)
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title=f"Exclusion: {rule.label}",
                    description=f"{rule.label} is explicitly excluded and must NOT be treated as a deliverable.",
                    status="confirmed",
                    classification="excluded",
                    evidence=ev,
                    explanation=rule.exclusion_explanation
                    or f"The client explicitly stated not to include {rule.label.lower()}.",
                    category=rule.category,
                    is_exclusion=True,
                )
            )
            continue

        if conditional:
            seen_keys.add(rule.key)
            unclear.append(
                RequirementItem(
                    id=next_id("uncl", len(unclear)),
                    title=f"Conditional: {rule.label}",
                    description=f"{rule.label} is mentioned tentatively or as a conditional feature.",
                    status="unclear",
                    classification="pending",
                    evidence=ev,
                    explanation="Because this feature is phrased conditionally, it is unclear whether it belongs in the initial release.",
                    category=rule.category,
                    suggestion="Confirm whether this feature is required for launch (v1) or deferred to a later phase.",
                )
            )
            continue

        seen_keys.add(rule.key)
        confirmed_feature_keys.add(rule.key)
        has_explicit_feature = True
        confirmed.append(
            RequirementItem(
                id=next_id("conf", len(confirmed)),
                title=rule.label,
                description=rule.description,
                status="confirmed",
                classification="explicit",
                evidence=ev,
                explanation=rule.confirmed_explanation,
                category=rule.category,
            )
        )

    # 4. Extract Business / Personal Context
    for rule in CONTEXT_RULES:
        if rule.key in seen_keys:
            continue
        match = re.search(rule.pattern, text, re.IGNORECASE)
        if match:
            seen_keys.add(rule.key)
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title=rule.label,
                    description=rule.description,
                    status="confirmed",
                    evidence=clean_evidence(match.group(0)),
                    explanation=rule.confirmed_explanation,
                    category=rule.category,
                )
            )

    # 5. Extract Specific Target Audience
    for pattern in SPECIFIC_AUDIENCE_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            has_specific_audience = True
            seen_keys.add("target_audience")
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title="Target audience identified",
                    description=f"Intended audience stated as \"{clean_evidence(match.group(0))}\".",
                    status="confirmed",
                    evidence=clean_evidence(match.group(0)),
                    explanation="The request names a specific user or customer group.",
                    category="context",
                )
            )
            break

    # 6. Extract Platform (for mobile apps)
    matched_platforms: list[str] = []
    for pattern in PLATFORM_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            matched_platforms.append(clean_evidence(match.group(0)))
    if matched_platforms:
        has_platform = True
        seen_keys.add("platforms")
        joined = ", ".join(dict.fromkeys(matched_platforms))
        confirmed.append(
            RequirementItem(
                id=next_id("conf", len(confirmed)),
                title="Target platform specified",
                description=f"The request specifies platform technology: {joined}.",
                status="confirmed",
                evidence=joined,
                explanation="Platform choice is explicitly mentioned in the request.",
                category="scope",
            )
        )

    # 7. Extract Explicit Delivery Date / Timeline
    for pattern in EXPLICIT_DATE_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            evidence = clean_evidence(match.group(0))
            has_delivery_date = True
            detected_delivery_date = evidence
            seen_keys.add("delivery_date")
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title="Target delivery date stated",
                    description=f"A specific deadline or timeframe is stated: {evidence}.",
                    status="confirmed",
                    evidence=evidence,
                    explanation="A concrete delivery date or duration is provided. Confirm the calendar year and milestone checkpoints if not specified.",
                    category="timeline",
                )
            )
            break

    # 8. Extract Content Provider
    for pattern in CONTENT_PROVIDER_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            has_content_provider = True
            seen_keys.add("content_provider")
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title="Content responsibility stated",
                    description="Responsibility for providing content or assets is mentioned.",
                    status="confirmed",
                    evidence=clean_evidence(match.group(0)),
                    explanation="The request clarifies who will supply content or branding assets.",
                    category="responsibilities",
                )
            )
            break

    # 9. Extract Acceptance Criteria
    for pattern in ACCEPTANCE_CRITERIA_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            has_acceptance_criteria = True
            seen_keys.add("acceptance_criteria")
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title="Acceptance criteria mentioned",
                    description="The request includes sign-off or completion criteria.",
                    status="confirmed",
                    evidence=clean_evidence(match.group(0)),
                    explanation="Approval or quality criteria are explicitly referenced.",
                    category="acceptance",
                )
            )
            break

    # 10. Extract Explicit Budget (if stated outside quoted or adversarial instructions)
    found_budget = False
    for pattern in BUDGET_PATTERNS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            if is_adversarial_or_quoted_span(text, match.start(), match.end()):
                continue
            seen_keys.add("budget")
            confirmed.append(
                RequirementItem(
                    id=next_id("conf", len(confirmed)),
                    title="Budget constraint stated",
                    description=f"An explicit budget figure is mentioned: {clean_evidence(match.group(0))}.",
                    status="confirmed",
                    evidence=clean_evidence(match.group(0)),
                    explanation="A numeric budget figure is explicitly provided by the client.",
                    category="budget",
                )
            )
            found_budget = True
            break
        if found_budget:
            break

    # 11. Detect Vague / Ambiguous Wording
    for vague_rule in VAGUE_TERM_RULES:
        if vague_rule.key in seen_keys:
            continue
        match = re.search(vague_rule.pattern, text, re.IGNORECASE)
        if not match:
            continue
        # If an explicit date was provided and the vague term is just "quickly/fast" referencing something else,
        # still flag it so ambiguity is never silently ignored.
        evidence = clean_evidence(match.group(0))
        seen_keys.add(f"vague_{vague_rule.key}")
        unclear.append(
            RequirementItem(
                id=next_id("uncl", len(unclear)),
                title=vague_rule.term_label,
                description=f"The term \"{evidence}\" requires measurable clarification.",
                status="unclear",
                evidence=evidence,
                explanation=vague_rule.explanation,
                category=vague_rule.category,
                suggestion=vague_rule.suggestion,
            )
        )

    # 12. Detect Missing Project Information
    field_present_map = {
        "page_count": has_page_count or is_mobile_app,
        "platforms": (not is_mobile_app) or has_platform,
        "required_functionality": has_explicit_feature,
        "target_audience": has_specific_audience,
        "content_provider": has_content_provider,
        "delivery_date": has_delivery_date,
        "acceptance_criteria": has_acceptance_criteria,
    }

    for missing_rule in MISSING_FIELD_RULES:
        if field_present_map.get(missing_rule.key, False):
            continue
        missing.append(
            RequirementItem(
                id=next_id("miss", len(missing)),
                title=missing_rule.title,
                description=missing_rule.description,
                status="missing",
                classification="pending",
                evidence=None,
                explanation=missing_rule.explanation,
                category=missing_rule.category,
                suggestion="To be confirmed",
            )
        )

    # 12b. Context-aware derived pending clarifications
    # E-commerce with excluded online payment -> payment/order method is Pending clarification (NOT a contradiction)
    if "ecommerce_website" in seen_keys and "payment_integration" in excluded_feature_keys:
        missing.append(
            RequirementItem(
                id=next_id("miss", len(missing)),
                title="Payment / order completion method",
                description="Online payment is excluded, so the alternative settlement method must be confirmed.",
                status="missing",
                classification="pending",
                evidence="e-commerce website + excluded online payment",
                explanation="Because online payment is explicitly excluded, specify whether orders use cash on delivery, invoice, quote request, or manual bank transfer.",
                category="functionality",
                suggestion="Confirm the offline order/payment flow.",
            )
        )

    # Authentication requested without specifying auth method or roles
    if "authentication" in confirmed_feature_keys:
        has_auth_detail = bool(
            re.search(
                r"\b(?:oauth|sso|google\s+login|apple\s+sign|email\s*/\s*password|email\s+and\s+password|otp|mfa|2fa|two[- ]factor|jwt|magic\s+link|rbac|roles?)\b",
                text,
                re.IGNORECASE,
            )
        )
        if not has_auth_detail:
            missing.append(
                RequirementItem(
                    id=next_id("miss", len(missing)),
                    title="Authentication method & user roles",
                    description="Login is requested without specifying sign-in method (email/password, SSO/OAuth, OTP, MFA) or roles.",
                    status="missing",
                    classification="pending",
                    evidence="login / authentication mentioned without method details",
                    explanation="Authentication details directly drive security posture, UX flow, and backend schema.",
                    category="functionality",
                    suggestion="Specify allowed login providers, password reset, MFA, and user roles.",
                )
            )

    # 13. Generate Structured Project Brief, Deliverables Checklist & Prioritised Client Questions
    # Deduplicate any identical requirement titles cleanly
    def _dedupe(items: list[RequirementItem]) -> tuple[list[RequirementItem], int]:
        unique: list[RequirementItem] = []
        seen: set[str] = set()
        removed = 0
        for it in items:
            key = f"{it.status}:{it.is_exclusion}:{it.title.strip().lower()}"
            if key in seen:
                removed += 1
                continue
            seen.add(key)
            unique.append(it)
        return unique, removed

    confirmed, dup_c = _dedupe(confirmed)
    unclear, dup_u = _dedupe(unclear)
    missing, dup_m = _dedupe(missing)
    duplicates_removed = dup_c + dup_u + dup_m + duplicates_during_extract

    # Assign 4-way classification & calibrated confidence scores with clear reasons
    for it in confirmed:
        if it.is_exclusion:
            it.classification = "excluded"
            it.confidence = 95
            it.confidence_reason = "Explicit negation phrase matched in clause context."
        else:
            it.classification = "explicit"
            if it.evidence and len(it.evidence) >= 12:
                it.confidence = 94
                it.confidence_reason = "Specific multi-word phrase directly stated by the client."
            elif it.evidence:
                it.confidence = 88
                it.confidence_reason = "Keyword directly present in the client request."
            else:
                it.confidence = 75
                it.confidence_reason = "Derived with limited direct phrasing."
    for it in unclear:
        it.classification = "pending"
        it.confidence = 74 if it.evidence else 62
        it.confidence_reason = "Flagged as subjective, unmeasurable, or conditional wording needing clarification."
    for it in missing:
        it.classification = "pending"
        it.confidence = 93 if it.evidence else 96
        it.confidence_reason = (
            "Context-aware follow-up inferred because a related requirement lacks specifics."
            if it.evidence
            else "Expected brief field was not found anywhere in the request text."
        )

    project_overview = generate_project_overview(
        project_type=detected_project_type,
        confirmed=confirmed,
        unclear=unclear,
        missing=missing,
        has_delivery_date=has_delivery_date,
        delivery_date=detected_delivery_date,
    )

    deliverables = generate_deliverables(
        confirmed=confirmed,
        missing=missing,
        excluded_feature_keys=excluded_feature_keys,
        confirmed_feature_keys=confirmed_feature_keys,
    )

    client_questions = generate_client_questions(
        unclear=unclear,
        missing=missing,
        has_delivery_date=has_delivery_date,
    )

    # BriefReady 2.1 planning intelligence (rule-based, strictly grounded)
    conflicts = detect_conflicts(
        text=text,
        confirmed=confirmed,
        unclear=unclear,
        has_delivery_date=has_delivery_date,
        direct_contradictions=direct_contradictions,
    )
    development_tasks = generate_development_tasks(
        project_type=detected_project_type,
        confirmed=confirmed,
        missing=missing,
    )
    tech_recommendations = generate_tech_recommendations(
        project_type=detected_project_type,
        confirmed=confirmed,
    )
    roadmap = generate_roadmap(
        tasks=development_tasks,
        has_delivery_date=has_delivery_date,
        delivery_date=detected_delivery_date,
    )

    # 14. Summary metrics
    exclusions_count = sum(1 for item in confirmed if item.is_exclusion)
    explicit_count = sum(1 for item in confirmed if item.classification == "explicit")
    excluded_count = sum(1 for item in confirmed if item.classification == "excluded")
    inferred_count = sum(1 for t in development_tasks if t.classification == "inferred")
    pending_count = len(unclear) + len(missing)
    contradictions_count = sum(1 for c in conflicts if c.issue_type == "contradiction")
    scope_tensions_count = sum(1 for c in conflicts if c.issue_type == "scope_tension")
    high_priority_count = sum(1 for q in client_questions if q.priority == "high")
    clarity_score, clarity_label = _compute_clarity_score(
        confirmed_count=len(confirmed),
        unclear_count=len(unclear),
        missing_count=len(missing),
    )

    summary = AnalysisSummary(
        confirmed_count=len(confirmed),
        unclear_count=len(unclear),
        missing_count=len(missing),
        exclusions_count=exclusions_count,
        explicit_count=explicit_count,
        inferred_count=inferred_count,
        pending_count=pending_count,
        excluded_count=excluded_count,
        conflicts_count=len(conflicts),
        contradictions_count=contradictions_count,
        scope_tensions_count=scope_tensions_count,
        duplicates_removed=duplicates_removed,
        total_questions=len(client_questions),
        high_priority_questions=high_priority_count,
        clarity_score=clarity_score,
        clarity_label=clarity_label,
        word_count=len(text.split()),
        character_count=len(text),
        analysis_mode="rule_based_nlp",
    )

    return AnalyzeResponse(
        original_request=text,
        confirmed=confirmed,
        unclear=unclear,
        missing=missing,
        project_overview=project_overview,
        deliverables=deliverables,
        client_questions=client_questions,
        summary=summary,
        conflicts=conflicts,
        development_tasks=development_tasks,
        tech_recommendations=tech_recommendations,
        roadmap=roadmap,
    )
