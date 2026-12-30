"""Deterministic anti-hallucination guardrails for AI-generated brief analyses.

Enforces the BriefReady 3.0 security & integrity contract:
1. Verbatim evidence substring match (whitespace & case normalized).
2. Claim-to-quote lexical/semantic alignment check (a real quote alone does NOT
   validate an unrelated AI-generated requirement).
3. Strict REJECTION of unsupported `explicit` or `excluded` claims (never
   silently downgraded to `inferred` requirements).
4. Preservation of deterministic exclusions from `RuleBasedProvider`.
5. No invented deadlines when no date/duration is stated in the request.
6. Inferred/pending tasks are never marked `confirmed`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .models import AnalyzeResponse, RequirementItem
from .rules import EXPLICIT_DATE_PATTERNS


_STOPWORDS = frozenset(
    {
        "a", "an", "the", "and", "or", "for", "of", "to", "in", "on", "with",
        "is", "are", "be", "this", "that", "it", "as", "by", "at", "from",
        "not", "no", "do", "does", "will", "should", "must", "can", "may",
        "requested", "explicit", "explicitly", "excluded", "exclusion",
        "requirement", "feature", "client", "project", "user", "users",
        "include", "included", "including", "build", "create", "make",
        "need", "needs", "want", "wants", "develop", "specified", "stated",
        "mentioned", "provided", "functionality", "system", "support",
        "intended", "page", "pages", "but", "without", "avoid", "skip",
    }
)

# Synonym groups so legitimate paraphrases align with quoted evidence
# (e.g., claim "User login & authentication" matches quote "sign in").
_ALIGN_SYNONYMS: dict[str, set[str]] = {
    "authentication": {"login", "log", "signin", "sign", "signup", "auth", "account", "accounts", "password", "oauth", "sso", "registration", "register"},
    "login": {"login", "log", "signin", "sign", "auth", "authentication", "account", "password", "oauth", "sso"},
    "payment": {"payment", "payments", "pay", "stripe", "paypal", "razorpay", "checkout", "billing", "card", "transaction"},
    "ecommerce": {"ecommerce", "e-commerce", "store", "shop", "shopping", "cart", "catalog", "product", "products"},
    "commerce": {"ecommerce", "e-commerce", "store", "shop", "shopping", "cart", "catalog", "product", "products"},
    "portfolio": {"portfolio", "showcase", "gallery", "work", "projects"},
    "mobile": {"mobile", "ios", "android", "iphone", "ipad", "flutter", "phone", "app"},
    "application": {"app", "application", "platform", "portal", "software", "web", "mobile"},
    "website": {"website", "site", "web", "homepage", "page", "pages", "store", "shop"},
    "contact": {"contact", "form", "inquiry", "enquiry", "reach", "email", "message"},
    "booking": {"booking", "book", "appointment", "appointments", "schedule", "scheduling", "reservation", "reservations", "calendar"},
    "notification": {"notification", "notifications", "alert", "alerts", "email", "sms", "push"},
    "notifications": {"notification", "notifications", "alert", "alerts", "email", "sms", "push"},
    "search": {"search", "filter", "filtering", "find", "lookup", "query"},
    "admin": {"admin", "dashboard", "panel", "management", "backoffice", "back-office"},
    "chat": {"chat", "chatbot", "messaging", "message", "messages", "live"},
    "analytics": {"analytics", "reporting", "reports", "metrics", "stats", "tracking", "insights"},
    "multilingual": {"multilingual", "language", "languages", "translation", "translate", "i18n", "localization", "localisation"},
    "responsive": {"responsive", "mobile-friendly", "mobile", "tablet", "desktop", "screens"},
    "delivery": {"deliver", "delivery", "deadline", "due", "launch", "by", "before", "week", "weeks", "month", "months", "day", "days", "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"},
    "budget": {"budget", "cost", "price", "usd", "eur", "gbp", "inr", "dollar", "dollars", "rs"},
    "business": {"business", "company", "startup", "agency", "firm", "brand", "organization", "organisation"},
    "cms": {"cms", "blog", "content", "articles", "posts", "edit"},
}


@dataclass
class GuardrailReport:
    response: AnalyzeResponse
    evidence_verified_count: int
    evidence_rejected_count: int
    exclusions_preserved_count: int


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _tokenize_content(text: str) -> set[str]:
    raw_tokens = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)?", text.lower())
    return {t for t in raw_tokens if len(t) >= 2 and t not in _STOPWORDS}


def is_verbatim_evidence(evidence: str | None, original_request: str) -> bool:
    """Return True iff `evidence` is a non-empty verbatim substring of `original_request`."""
    if not evidence or not evidence.strip():
        return False
    norm_ev = _normalize_ws(evidence).strip(".,;:\"'")
    if len(norm_ev) < 2:
        return False
    return norm_ev in _normalize_ws(original_request)


def is_evidence_aligned(item: RequirementItem) -> bool:
    """Check whether the quoted evidence actually supports the claimed requirement.

    Prevents a real but unrelated quote (e.g., claim="Payment integration" with
    evidence="Build a website") from passing validation.
    """
    evidence = item.evidence or ""
    claim_tokens = _tokenize_content(f"{item.title} {item.category}")
    ev_tokens = _tokenize_content(evidence)
    ev_raw = set(re.findall(r"[a-z0-9-]+", evidence.lower()))

    # Numeric alignment (e.g., "3 pages" <-> "three-page" / "3 pages", "$5,000" <-> "5000")
    word_nums = {"one": "1", "single": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10"}
    expanded_ev = set(ev_tokens) | ev_raw
    for w, d in word_nums.items():
        if w in expanded_ev:
            expanded_ev.add(d)

    if not claim_tokens:
        return False

    for token in claim_tokens:
        if token in expanded_ev:
            return True
        # Substring stem overlap for plurals/hyphenated words (e.g. "payment" <-> "payments")
        if any(len(et) >= 4 and (token.startswith(et[:4]) or et.startswith(token[:4])) for et in expanded_ev):
            return True
        # Synonym group match
        syn_group = _ALIGN_SYNONYMS.get(token)
        if syn_group and (syn_group & expanded_ev):
            return True

    return False


def _has_explicit_date_in_text(text: str) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in EXPLICIT_DATE_PATTERNS)


def apply_guardrails(
    candidate: AnalyzeResponse,
    original_request: str,
    deterministic_baseline: AnalyzeResponse,
) -> GuardrailReport:
    """Validate and harden an AI-produced AnalyzeResponse against strict guardrails."""
    verified_count = 0
    rejected_count = 0
    exclusions_preserved = 0

    # 1. Verify every explicit / excluded claim in `confirmed`:
    #    - Must have verbatim evidence substring in original_request
    #    - Must show claim-to-quote alignment
    #    - Unsupported claims are REJECTED outright (dropped, NOT downgraded to inferred)
    kept_confirmed: list[RequirementItem] = []
    for item in candidate.confirmed:
        if not is_verbatim_evidence(item.evidence, original_request):
            rejected_count += 1
            continue
        if not is_evidence_aligned(item):
            rejected_count += 1
            continue
        verified_count += 1
        kept_confirmed.append(item)

    # 2. Preserve all deterministic exclusions (AI must never drop or flip explicit exclusions)
    existing_excl_titles = {
        i.title.strip().lower() for i in kept_confirmed if i.is_exclusion or i.classification == "excluded"
    }
    for base_item in deterministic_baseline.confirmed:
        if not (base_item.is_exclusion or base_item.classification == "excluded"):
            continue
        if base_item.title.strip().lower() not in existing_excl_titles:
            kept_confirmed.append(base_item.model_copy())
            existing_excl_titles.add(base_item.title.strip().lower())
            exclusions_preserved += 1
            verified_count += 1

    # Also ensure AI cannot keep a positive requirement that contradicts a deterministic exclusion
    # unless the deterministic baseline itself detected that same-feature contradiction.
    det_contradiction_titles = {
        c.title.lower() for c in deterministic_baseline.conflicts if c.issue_type == "contradiction"
    }
    det_excluded_keywords = {
        re.sub(r"^exclusion:\s*", "", b.title.lower()).strip()
        for b in deterministic_baseline.confirmed
        if b.is_exclusion or b.classification == "excluded"
    }
    final_confirmed: list[RequirementItem] = []
    for item in kept_confirmed:
        if not (item.is_exclusion or item.classification == "excluded"):
            lower_title = item.title.lower()
            conflicts_det_excl = any(kw and kw in lower_title for kw in det_excluded_keywords)
            is_known_contradiction = any(kw and kw in dt for kw in det_excluded_keywords for dt in det_contradiction_titles)
            if conflicts_det_excl and not is_known_contradiction:
                rejected_count += 1
                continue
        final_confirmed.append(item)

    # 3. Validate `unclear` items: if an evidence quote is supplied, it must be verbatim
    kept_unclear: list[RequirementItem] = []
    for item in candidate.unclear:
        if item.evidence and not is_verbatim_evidence(item.evidence, original_request):
            rejected_count += 1
            continue
        if item.classification not in ("pending", "inferred"):
            item.classification = "pending"
        kept_unclear.append(item)

    # 4. Never invent deadlines when the client request contains no date/duration
    has_date = _has_explicit_date_in_text(original_request)
    overview = candidate.project_overview.model_copy()
    roadmap = [p.model_copy() for p in candidate.roadmap]
    if not has_date:
        overview.delivery_date = "To be confirmed."
        for phase in roadmap:
            phase.timing_label = "Timeline: To be confirmed."

    # 5. Enforce safety rule: inferred / pending tasks are NEVER marked confirmed
    safe_tasks = []
    for task in candidate.development_tasks:
        t = task.model_copy()
        if t.classification != "explicit":
            t.status = "to_be_confirmed"
        safe_tasks.append(t)

    # 6. Never turn deterministic exclusions into deliverables
    safe_deliverables = []
    for deliv in candidate.deliverables:
        d_title = deliv.title.lower()
        if any(kw and kw in d_title for kw in det_excluded_keywords):
            rejected_count += 1
            continue
        safe_deliverables.append(deliv)

    # Recompute summary counts strictly from validated items
    exclusions_count = sum(1 for i in final_confirmed if i.is_exclusion or i.classification == "excluded")
    summary = candidate.summary.model_copy()
    summary.confirmed_count = len(final_confirmed)
    summary.unclear_count = len(kept_unclear)
    summary.missing_count = len(candidate.missing)
    summary.exclusions_count = exclusions_count
    summary.explicit_count = sum(1 for i in final_confirmed if i.classification == "explicit")
    summary.excluded_count = exclusions_count
    summary.pending_count = len(kept_unclear) + len(candidate.missing)
    summary.inferred_count = sum(1 for t in safe_tasks if t.classification == "inferred")
    summary.contradictions_count = sum(1 for c in candidate.conflicts if c.issue_type == "contradiction")
    summary.scope_tensions_count = sum(1 for c in candidate.conflicts if c.issue_type == "scope_tension")
    summary.conflicts_count = len(candidate.conflicts)
    summary.total_questions = len(candidate.client_questions)
    summary.high_priority_questions = sum(1 for q in candidate.client_questions if q.priority == "high")

    validated = candidate.model_copy(
        update={
            "original_request": original_request,
            "confirmed": final_confirmed,
            "unclear": kept_unclear,
            "project_overview": overview,
            "deliverables": safe_deliverables,
            "development_tasks": safe_tasks,
            "roadmap": roadmap,
            "summary": summary,
        }
    )

    return GuardrailReport(
        response=validated,
        evidence_verified_count=verified_count,
        evidence_rejected_count=rejected_count,
        exclusions_preserved_count=exclusions_preserved,
    )
