"""Real-world 22-brief NLP validation suite for BriefReady 2.2.

Evaluates requirement extraction, explicit vs inferred classification,
exclusion detection, contradiction vs scope-tension vs clarification,
conditional handling, and missing-information detection across realistic briefs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from app.analyzer import analyze_request


@dataclass
class ValidationCase:
    id: str
    domain: str
    text: str
    checks: list[tuple[str, Callable[[dict], bool]]] = field(default_factory=list)


def _titles(items: list[dict]) -> list[str]:
    return [i["title"].lower() for i in items]


def _has_confirmed(data: dict, needle: str, classification: str | None = None) -> bool:
    for item in data["confirmed"]:
        if needle.lower() in item["title"].lower():
            if classification is None or item.get("classification") == classification:
                return True
    return False


def _has_missing(data: dict, needle: str) -> bool:
    return any(needle.lower() in t for t in _titles(data["missing"]))


def _has_unclear(data: dict, needle: str) -> bool:
    return any(needle.lower() in t or needle.lower() in (i.get("evidence") or "").lower() for i in data["unclear"] for t in [i["title"].lower()])


def _has_issue(data: dict, issue_type: str) -> bool:
    return any(i.get("issue_type") == issue_type for i in data["conflicts"])


CASES: list[ValidationCase] = [
    ValidationCase(
        id="B01",
        domain="E-commerce",
        text="Build an e-commerce website, but do not include online payment.",
        checks=[
            ("ecommerce explicit", lambda d: _has_confirmed(d, "e-commerce", "explicit")),
            ("payment excluded", lambda d: _has_confirmed(d, "payment", "excluded")),
            ("payment method pending", lambda d: _has_missing(d, "payment / order completion")),
            ("no contradiction", lambda d: not _has_issue(d, "contradiction")),
            ("no payment deliverable", lambda d: not any("payment" in x["title"].lower() for x in d["deliverables"])),
        ],
    ),
    ValidationCase(
        id="B02",
        domain="E-commerce",
        text="Create an online store for local customers with product catalog, shopping cart, and Stripe payments by May 1.",
        checks=[
            ("ecommerce explicit", lambda d: _has_confirmed(d, "e-commerce", "explicit")),
            ("product catalog", lambda d: _has_confirmed(d, "product catalog", "explicit")),
            ("shopping cart", lambda d: _has_confirmed(d, "shopping cart", "explicit")),
            ("payment explicit", lambda d: _has_confirmed(d, "payment", "explicit")),
            ("delivery date stated", lambda d: _has_confirmed(d, "delivery date", "explicit")),
            ("audience detected", lambda d: _has_confirmed(d, "target audience", "explicit")),
        ],
    ),
    ValidationCase(
        id="B03",
        domain="Portfolio",
        text="Create a three-page portfolio website with a contact form. Deliver it by February 15.",
        checks=[
            ("portfolio explicit", lambda d: _has_confirmed(d, "portfolio", "explicit")),
            ("3 pages", lambda d: _has_confirmed(d, "3 pages", "explicit")),
            ("contact form", lambda d: _has_confirmed(d, "contact form", "explicit")),
            ("date stated", lambda d: "February 15" in d["project_overview"]["delivery_date"]),
        ],
    ),
    ValidationCase(
        id="B04",
        domain="Portfolio",
        text="I need a clean, modern one-page portfolio site quickly for my freelance work.",
        checks=[
            ("portfolio explicit", lambda d: _has_confirmed(d, "portfolio", "explicit")),
            ("1 page", lambda d: _has_confirmed(d, "1 pages", "explicit") or _has_confirmed(d, "1 page", "explicit") or _has_confirmed(d, "page count", "explicit")),
            ("modern unclear", lambda d: _has_unclear(d, "modern")),
            ("quickly unclear", lambda d: _has_unclear(d, "quickly")),
            ("deadline tension", lambda d: _has_issue(d, "scope_tension")),
        ],
    ),
    ValidationCase(
        id="B05",
        domain="Mobile App",
        text="Develop a simple mobile application with login and payment functionality.",
        checks=[
            ("mobile app explicit", lambda d: _has_confirmed(d, "mobile", "explicit")),
            ("auth explicit", lambda d: _has_confirmed(d, "login", "explicit")),
            ("payment explicit", lambda d: _has_confirmed(d, "payment", "explicit")),
            ("platform missing", lambda d: _has_missing(d, "platform")),
            ("auth details missing", lambda d: _has_missing(d, "authentication method")),
            ("simple scope tension", lambda d: _has_issue(d, "scope_tension")),
        ],
    ),
    ValidationCase(
        id="B06",
        domain="Mobile App",
        text="Build an iOS and Android app for fitness enthusiasts with push notifications and user login using OAuth. Budget is $15,000.",
        checks=[
            ("platform explicit", lambda d: _has_confirmed(d, "platform", "explicit")),
            ("notifications explicit", lambda d: _has_confirmed(d, "notifications", "explicit")),
            ("budget explicit", lambda d: _has_confirmed(d, "budget", "explicit")),
            ("no missing auth details", lambda d: not _has_missing(d, "authentication method")),
        ],
    ),
    ValidationCase(
        id="B07",
        domain="Booking System",
        text="We need a clinic appointment booking system with email alerts and an admin panel for doctors and patients.",
        checks=[
            ("booking explicit", lambda d: _has_confirmed(d, "booking", "explicit")),
            ("notifications explicit", lambda d: _has_confirmed(d, "notifications", "explicit")),
            ("admin panel explicit", lambda d: _has_confirmed(d, "admin panel", "explicit")),
        ],
    ),
    ValidationCase(
        id="B08",
        domain="Booking System",
        text="Build a salon reservation website ASAP, without online payment, budget around $2,500.",
        checks=[
            ("booking explicit", lambda d: _has_confirmed(d, "booking", "explicit")),
            ("payment excluded", lambda d: _has_confirmed(d, "payment", "excluded")),
            ("budget explicit", lambda d: _has_confirmed(d, "budget", "explicit")),
            ("asap unclear", lambda d: _has_unclear(d, "asap")),
        ],
    ),
    ValidationCase(
        id="B09",
        domain="SaaS",
        text="Create a scalable B2B SaaS web platform with user login, analytics dashboard, and maybe live chat later if budget allows.",
        checks=[
            ("web app explicit", lambda d: _has_confirmed(d, "web application", "explicit")),
            ("auth explicit", lambda d: _has_confirmed(d, "login", "explicit")),
            ("analytics explicit", lambda d: _has_confirmed(d, "analytics", "explicit")),
            ("chat conditional pending", lambda d: _has_unclear(d, "chat")),
            ("scalable unclear", lambda d: _has_unclear(d, "scalable")),
        ],
    ),
    ValidationCase(
        id="B10",
        domain="SaaS",
        text="Build a multi-language admin dashboard web application with search and filtering, without mobile app support.",
        checks=[
            ("dashboard/web app explicit", lambda d: _has_confirmed(d, "web application", "explicit") or _has_confirmed(d, "dashboard", "explicit")),
            ("multilingual explicit", lambda d: _has_confirmed(d, "multi-language", "explicit")),
            ("search explicit", lambda d: _has_confirmed(d, "search", "explicit")),
            ("mobile app excluded", lambda d: _has_confirmed(d, "mobile", "excluded")),
        ],
    ),
    ValidationCase(
        id="B11",
        domain="Education",
        text="Develop an online learning website for students with user registration, search, and a blog section. We will provide all content.",
        checks=[
            ("website explicit", lambda d: _has_confirmed(d, "website", "explicit")),
            ("audience detected", lambda d: _has_confirmed(d, "target audience", "explicit")),
            ("auth explicit", lambda d: _has_confirmed(d, "login", "explicit")),
            ("cms/blog explicit", lambda d: _has_confirmed(d, "cms", "explicit") or _has_confirmed(d, "content management", "explicit")),
            ("content provider stated", lambda d: _has_confirmed(d, "content responsibility", "explicit")),
        ],
    ),
    ValidationCase(
        id="B12",
        domain="Education",
        text="Build a responsive educational platform for teachers to manage courses, with acceptance criteria: passes all QA review within 6 weeks.",
        checks=[
            ("responsive explicit", lambda d: _has_confirmed(d, "responsive", "explicit")),
            ("acceptance criteria stated", lambda d: _has_confirmed(d, "acceptance", "explicit")),
            ("timeline stated", lambda d: _has_confirmed(d, "delivery date", "explicit")),
        ],
    ),
    ValidationCase(
        id="B13",
        domain="Contradiction",
        text="Build a web application with user login. Do not include user login.",
        checks=[
            ("contradiction flagged", lambda d: _has_issue(d, "contradiction")),
        ],
    ),
    ValidationCase(
        id="B14",
        domain="Contradiction",
        text="Build a static website with no backend, including user login and booking system.",
        checks=[
            ("contradiction flagged", lambda d: _has_issue(d, "contradiction")),
        ],
    ),
    ValidationCase(
        id="B15",
        domain="Contradiction",
        text="Create a web store with Stripe payments and skip payment integration.",
        checks=[
            ("contradiction flagged", lambda d: _has_issue(d, "contradiction")),
        ],
    ),
    ValidationCase(
        id="B16",
        domain="Exclusion",
        text="Create a company website with a contact form. Exclude blog, live chat, and analytics.",
        checks=[
            ("website explicit", lambda d: _has_confirmed(d, "website", "explicit")),
            ("contact form explicit", lambda d: _has_confirmed(d, "contact form", "explicit")),
            ("cms excluded", lambda d: _has_confirmed(d, "content management", "excluded")),
            ("chat excluded", lambda d: _has_confirmed(d, "chat", "excluded")),
            ("analytics excluded", lambda d: _has_confirmed(d, "analytics", "excluded")),
        ],
    ),
    ValidationCase(
        id="B17",
        domain="Exclusion",
        text="Build a landing page without login or shopping cart. Deliver in 2 weeks.",
        checks=[
            ("landing page explicit", lambda d: _has_confirmed(d, "landing page", "explicit")),
            ("auth excluded", lambda d: _has_confirmed(d, "login", "excluded")),
            ("cart excluded", lambda d: _has_confirmed(d, "shopping cart", "excluded")),
            ("delivery date stated", lambda d: _has_confirmed(d, "delivery date", "explicit")),
        ],
    ),
    ValidationCase(
        id="B18",
        domain="Budget/Deadline",
        text="Build a modern website quickly for my business with an affordable budget.",
        checks=[
            ("modern unclear", lambda d: _has_unclear(d, "modern")),
            ("quickly unclear", lambda d: _has_unclear(d, "quickly")),
            ("affordable unclear", lambda d: _has_unclear(d, "affordable")),
            ("delivery date missing", lambda d: _has_missing(d, "delivery date")),
        ],
    ),
    ValidationCase(
        id="B19",
        domain="Budget/Deadline",
        text="Need a 5-page business website with contact form, budget of $4,000, end of month launch.",
        checks=[
            ("5 pages explicit", lambda d: _has_confirmed(d, "5 pages", "explicit")),
            ("budget explicit", lambda d: _has_confirmed(d, "budget", "explicit")),
            ("delivery date stated", lambda d: _has_confirmed(d, "delivery date", "explicit")),
        ],
    ),
    ValidationCase(
        id="B20",
        domain="Conditional",
        text="Build a responsive website with contact form. Optional: add multilingual support in phase 2.",
        checks=[
            ("responsive explicit", lambda d: _has_confirmed(d, "responsive", "explicit")),
            ("contact form explicit", lambda d: _has_confirmed(d, "contact form", "explicit")),
            ("multilingual pending", lambda d: _has_unclear(d, "multi-language")),
        ],
    ),
    ValidationCase(
        id="B21",
        domain="Conditional",
        text="Create a web app with search, notifications, etc. Possibly add an admin panel depending on budget.",
        checks=[
            ("etc unclear", lambda d: _has_unclear(d, "open-ended") or _has_unclear(d, "etc")),
            ("admin panel pending", lambda d: _has_unclear(d, "admin panel")),
        ],
    ),
    ValidationCase(
        id="B22",
        domain="Duplicates & Tasks",
        text="Create a 4-page website with a contact form. Also include a contact form on the footer.",
        checks=[
            ("duplicates counted", lambda d: d["summary"]["duplicates_removed"] >= 1),
            ("single contact form", lambda d: sum(1 for c in d["confirmed"] if "contact form" in c["title"].lower()) == 1),
            ("inferred tasks not confirmed", lambda d: all(t["status"] == "to_be_confirmed" for t in d["development_tasks"] if t["classification"] == "inferred")),
        ],
    ),
]


def run_validation() -> int:
    total_checks = 0
    passed_checks = 0
    failures: list[str] = []

    for case in CASES:
        result = analyze_request(case.text).model_dump()
        for label, fn in case.checks:
            total_checks += 1
            if fn(result):
                passed_checks += 1
            else:
                failures.append(f"[{case.id} · {case.domain}] FAIL: {label}")

    print(f"NLP Validation: {passed_checks}/{total_checks} assertions passed across {len(CASES)} briefs.")
    if failures:
        print("\nFailures:")
        for f in failures:
            print("  -", f)
        return 1
    print("ALL 22 REAL-WORLD BRIEFS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_validation())
