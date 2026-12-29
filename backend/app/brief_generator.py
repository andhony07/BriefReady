"""Generates the editable structured project brief and deliverables checklist."""

from __future__ import annotations

from .models import DeliverableItem, ProjectOverview, RequirementItem
from .rules import FEATURE_RULES, MISSING_FIELD_RULES, PROJECT_TYPE_RULES


def generate_project_overview(
    project_type: str,
    confirmed: list[RequirementItem],
    unclear: list[RequirementItem],
    missing: list[RequirementItem],
    has_delivery_date: bool,
    delivery_date: str,
) -> ProjectOverview:
    """Construct a structured, editable project brief strictly from analysis results."""
    positive_confirmed = [item for item in confirmed if not item.is_exclusion]
    exclusions = [
        f"{item.title} (Evidence: \"{item.evidence}\")" if item.evidence else item.title
        for item in confirmed
        if item.is_exclusion
    ]

    brief_title = f"{project_type} — Project Brief" if project_type != "Project" else "Project Brief (Draft)"

    summary_parts = [
        f"This draft brief captures the explicitly stated requirements for a {project_type.lower()}."
    ]
    if exclusions:
        summary_parts.append(
            f"It also records {len(exclusions)} explicit scope exclusion(s) stated by the client."
        )
    if unclear or missing:
        summary_parts.append(
            f"Before delivery commitment, {len(unclear)} unclear item(s) and {len(missing)} missing detail(s) must be confirmed."
        )

    objectives = [
        f"Deliver the requested {project_type.lower()} aligned strictly with confirmed scope."
    ]
    for item in positive_confirmed:
        if item.category == "functionality":
            objectives.append(f"Provide {item.title.lower()} as explicitly requested.")
        elif item.category == "context":
            objectives.append(f"Support the stated context: {item.title.lower()}.")

    confirmed_lines = [
        f"{item.title} — \"{item.evidence}\"" if item.evidence else item.title
        for item in positive_confirmed
    ]
    if not confirmed_lines:
        confirmed_lines = ["No concrete functional requirements explicitly confirmed yet."]

    unclear_lines = [
        f"\"{item.evidence}\" ({item.title}) — {item.explanation}" if item.evidence else item.title
        for item in unclear
    ]

    missing_lines = [
        f"{item.title}: To be confirmed." for item in missing
    ]

    delivery_line = delivery_date if has_delivery_date else "To be confirmed."

    constraints: list[str] = [
        f"Delivery date: {delivery_line}",
    ]
    if exclusions:
        for exc in exclusions:
            constraints.append(f"Out of scope: {exc}")
    if any(m.title == "Content provider" for m in missing):
        constraints.append("Content ownership: To be confirmed.")
    if any(m.title == "Acceptance criteria" for m in missing):
        constraints.append("Approval & sign-off process: To be confirmed.")

    open_decisions: list[str] = []
    for item in unclear:
        open_decisions.append(f"Clarify {item.title.lower()}.")
    for item in missing:
        open_decisions.append(f"Confirm {item.title.lower()}.")

    return ProjectOverview(
        title=brief_title,
        summary=" ".join(summary_parts),
        project_type=project_type,
        objectives=objectives,
        confirmed_requirements=confirmed_lines,
        unclear_requirements=unclear_lines,
        missing_information=missing_lines,
        constraints_and_responsibilities=constraints,
        open_decisions=open_decisions,
        delivery_date=delivery_line,
        exclusions=exclusions,
    )


def generate_deliverables(
    confirmed: list[RequirementItem],
    missing: list[RequirementItem],
    excluded_feature_keys: set[str],
    confirmed_feature_keys: set[str],
) -> list[DeliverableItem]:
    """Generate a deliverables checklist without turning exclusions or assumptions into deliverables."""
    deliverables: list[DeliverableItem] = []
    seen_titles: set[str] = set()

    def add_deliverable(
        title: str,
        description: str,
        status: str,
        evidence: str | None = None,
        source_category: str = "scope",
    ) -> None:
        norm = title.strip().lower()
        if norm in seen_titles:
            return
        seen_titles.add(norm)
        deliverables.append(
            DeliverableItem(
                id=f"del-{len(deliverables) + 1}",
                title=title,
                description=description,
                status=status,  # type: ignore[arg-type]
                completed=False,
                evidence=evidence,
                source_category=source_category,
            )
        )

    # 1. Core project type deliverables from positive confirmed items
    project_rule_by_label = {f"{r.label} requested".lower(): r for r in PROJECT_TYPE_RULES}
    for item in confirmed:
        if item.is_exclusion:
            continue
        if item.category == "project_type":
            rule = project_rule_by_label.get(item.title.lower())
            if rule and rule.deliverable_title:
                add_deliverable(
                    title=rule.deliverable_title,
                    description=rule.deliverable_description or item.description,
                    status="confirmed",
                    evidence=item.evidence,
                    source_category="scope",
                )
        elif item.title.endswith("pages specified"):
            add_deliverable(
                title=item.title.replace("specified", "structured"),
                description=f"Design and build the explicitly requested page count ({item.evidence}).",
                status="confirmed",
                evidence=item.evidence,
                source_category="scope",
            )

    # 2. Confirmed feature deliverables (NEVER add excluded features)
    for rule in FEATURE_RULES:
        if rule.key in excluded_feature_keys:
            continue
        if rule.key in confirmed_feature_keys and rule.deliverable_title:
            matching_item = next((c for c in confirmed if c.title == rule.label and not c.is_exclusion), None)
            add_deliverable(
                title=rule.deliverable_title,
                description=rule.deliverable_description or rule.description,
                status="confirmed",
                evidence=matching_item.evidence if matching_item else None,
                source_category="functionality",
            )

    # 3. Only selectively add unresolved deliverables (do NOT turn every missing field into a deliverable)
    missing_rule_by_title = {r.title: r for r in MISSING_FIELD_RULES}
    for item in missing:
        m_rule = missing_rule_by_title.get(item.title)
        if m_rule and m_rule.deliverable_note:
            add_deliverable(
                title=m_rule.deliverable_note,
                description=m_rule.description,
                status="to_be_confirmed",
                evidence=None,
                source_category=m_rule.category,
            )

    if any(m.title == "Required functionality" for m in missing):
        add_deliverable(
            title="Core feature specification (To be confirmed)",
            description="Define and approve exact interactive features before development starts.",
            status="to_be_confirmed",
            evidence=None,
            source_category="functionality",
        )

    return deliverables
