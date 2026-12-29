"""Generates prioritised client clarification questions from unclear and missing items."""

from __future__ import annotations

from .models import ClientQuestion, RequirementItem
from .rules import MISSING_FIELD_RULES, VAGUE_TERM_RULES


_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
_CATEGORY_ORDER = {
    "Scope": 0,
    "Functionality": 1,
    "Delivery": 2,
    "Responsibilities": 3,
    "Acceptance Criteria": 4,
}


def generate_client_questions(
    unclear: list[RequirementItem],
    missing: list[RequirementItem],
    has_delivery_date: bool,
) -> list[ClientQuestion]:
    """Build a deduplicated, impact-prioritised list of client questions."""
    questions: list[ClientQuestion] = []
    seen_texts: set[str] = set()

    def add_question(
        question: str,
        category: str,
        priority: str,
        rationale: str,
        related_item_id: str | None = None,
    ) -> None:
        normalized = question.strip().lower()
        if normalized in seen_texts:
            return
        seen_texts.add(normalized)
        questions.append(
            ClientQuestion(
                id=f"q-{len(questions) + 1}",
                question=question,
                category=category,
                priority=priority,  # type: ignore[arg-type]
                rationale=rationale,
                related_item_id=related_item_id,
            )
        )

    missing_by_title = {rule.title: rule for rule in MISSING_FIELD_RULES}
    vague_by_label = {rule.term_label: rule for rule in VAGUE_TERM_RULES}

    # 1. Questions from missing fields (highest scope/delivery impact)
    for item in missing:
        rule = missing_by_title.get(item.title)
        if rule:
            add_question(
                question=rule.question,
                category=rule.question_category,
                priority=rule.priority,
                rationale=rule.explanation,
                related_item_id=item.id,
            )
        else:
            add_question(
                question=f"Can you clarify the requirement for {item.title.lower()}?",
                category="Scope",
                priority="medium",
                rationale=item.explanation,
                related_item_id=item.id,
            )

    # 2. Questions from unclear / vague wording
    for item in unclear:
        # Avoid duplicate deadline question if delivery_date is already missing
        if item.category == "timeline" and not has_delivery_date:
            continue

        v_rule = vague_by_label.get(item.title)
        if v_rule:
            add_question(
                question=v_rule.question,
                category=v_rule.question_category,
                priority=v_rule.priority,
                rationale=v_rule.explanation,
                related_item_id=item.id,
            )
        elif item.title.startswith("Conditional:"):
            feature_name = item.title.replace("Conditional:", "").strip()
            add_question(
                question=f"Should \"{feature_name}\" be included in the initial launch or deferred to a later phase?",
                category="Functionality",
                priority="medium",
                rationale=item.explanation,
                related_item_id=item.id,
            )
        else:
            add_question(
                question=f"Can you provide more specific details about \"{item.evidence or item.title}\"?",
                category="Scope",
                priority="medium",
                rationale=item.explanation,
                related_item_id=item.id,
            )

    # Sort by priority first, then category impact order
    questions.sort(
        key=lambda q: (
            _PRIORITY_ORDER.get(q.priority, 3),
            _CATEGORY_ORDER.get(q.category, 5),
        )
    )

    # Re-assign clean sequential IDs after sorting
    for idx, q in enumerate(questions, start=1):
        q.id = f"q-{idx}"

    return questions
