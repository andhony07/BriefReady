"""Modular NLP rules and lexicons for BriefReady.

Keeping patterns declarative here makes it straightforward to expand domain
coverage, vague-term detection, and missing-field rules without touching the
core classification pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class PatternRule:
    key: str
    label: str
    pattern: str
    category: str
    description: str
    confirmed_explanation: str
    exclusion_explanation: Optional[str] = None
    deliverable_title: Optional[str] = None
    deliverable_description: Optional[str] = None


@dataclass(frozen=True)
class VagueTermRule:
    key: str
    term_label: str
    pattern: str
    category: str
    explanation: str
    suggestion: str
    question: str
    question_category: str
    priority: str  # "high" | "medium" | "low"


@dataclass(frozen=True)
class MissingFieldRule:
    key: str
    title: str
    category: str
    description: str
    explanation: str
    question: str
    question_category: str
    priority: str  # "high" | "medium" | "low"
    deliverable_note: Optional[str] = None


# ---------------------------------------------------------------------------
# Negation & conditional cue patterns
# ---------------------------------------------------------------------------

NEGATION_CUES: tuple[str, ...] = (
    r"\bdo\s+not\s+(?:include|add|build|need|want|use|require|support|implement|have)\b",
    r"\bdon'?t\s+(?:include|add|build|need|want|use|require|support|implement|have)\b",
    r"\bwithout\b",
    r"\bexclude(?:s|d|ing)?\b",
    r"\bno\s+(?:need\s+for|support\s+for)?\b",
    r"\bavoid(?:ing)?\b",
    r"\bskip(?:ping)?\b",
    r"\bnot\s+(?:needed|required|necessary|included|wanted)\b",
    r"\bout\s+of\s+scope\b",
    r"\bnever\s+(?:include|add|use)\b",
)

CONDITIONAL_CUES: tuple[str, ...] = (
    r"\bmaybe\b",
    r"\bperhaps\b",
    r"\bpossibly\b",
    r"\bmight\b",
    r"\bcould\s+(?:add|include|also|potentially)\b",
    r"\bif\s+(?:possible|needed|time|budget|applicable|necessary)\b",
    r"\boptional(?:ly)?\b",
    r"\bnice\s+to\s+have\b",
    r"\blater(?:\s+on)?\b",
    r"\bfuture\s+phase\b",
    r"\bphase\s*2\b",
    r"\beventually\b",
    r"\bdepending\s+on\b",
    r"\btbd\b",
    r"\bto\s+be\s+decided\b",
    r"\bnot\s+sure\b",
)

# ---------------------------------------------------------------------------
# Project / Deliverable types
# ---------------------------------------------------------------------------

PROJECT_TYPE_RULES: tuple[PatternRule, ...] = (
    PatternRule(
        key="ecommerce_website",
        label="E-commerce website",
        pattern=r"\b(?:e-?commerce|online\s+store|online\s+shop|web\s*store|shopping\s+(?:site|website|platform))\b",
        category="project_type",
        description="An e-commerce website is explicitly requested.",
        confirmed_explanation="The client clearly specifies an online store / e-commerce website as the core deliverable.",
        deliverable_title="E-commerce website",
        deliverable_description="Design and build the requested online store experience.",
    ),
    PatternRule(
        key="portfolio_website",
        label="Portfolio website",
        pattern=r"\bportfolio\s+(?:website|site|page)\b|\bportfolio\b",
        category="project_type",
        description="A portfolio website is explicitly requested.",
        confirmed_explanation="The client explicitly identifies a portfolio website as the project deliverable.",
        deliverable_title="Portfolio website",
        deliverable_description="Design and build the requested portfolio website.",
    ),
    PatternRule(
        key="landing_page",
        label="Landing page",
        pattern=r"\blanding\s+page\b",
        category="project_type",
        description="A landing page is explicitly requested.",
        confirmed_explanation="The request specifically names a landing page as the deliverable.",
        deliverable_title="Landing page",
        deliverable_description="Design and build the requested landing page.",
    ),
    PatternRule(
        key="mobile_app",
        label="Mobile application",
        pattern=r"\b(?:mobile\s+(?:app(?:lication)?)|android\s+app|ios\s+app|phone\s+app)\b",
        category="project_type",
        description="A mobile application is explicitly requested.",
        confirmed_explanation="The client clearly states that a mobile application is required.",
        deliverable_title="Mobile application",
        deliverable_description="Design and develop the requested mobile application.",
    ),
    PatternRule(
        key="web_app",
        label="Web application",
        pattern=r"\bweb\s*(?:app(?:lication)?|platform|portal|dashboard)\b",
        category="project_type",
        description="A web application is explicitly requested.",
        confirmed_explanation="The client explicitly requests a web application or platform.",
        deliverable_title="Web application",
        deliverable_description="Design and develop the requested web application.",
    ),
    PatternRule(
        key="dashboard",
        label="Dashboard",
        pattern=r"\b(?:admin\s+)?dashboard\b",
        category="project_type",
        description="A dashboard interface is explicitly requested.",
        confirmed_explanation="The request explicitly mentions building a dashboard.",
        deliverable_title="Dashboard interface",
        deliverable_description="Design and implement the requested dashboard views.",
    ),
    PatternRule(
        key="website",
        label="Website",
        pattern=r"\b(?:website|web\s+site|company\s+site|business\s+site|site)\b",
        category="project_type",
        description="A website is requested.",
        confirmed_explanation="The client explicitly states that they need a website.",
        deliverable_title="Website",
        deliverable_description="Design, build, and launch the requested website.",
    ),
    PatternRule(
        key="api_backend",
        label="Backend API",
        pattern=r"\b(?:rest\s+)?api\b|\bbackend\s+(?:service|system|server)\b",
        category="project_type",
        description="A backend API or service is explicitly requested.",
        confirmed_explanation="The request explicitly asks for a backend API or service.",
        deliverable_title="Backend API",
        deliverable_description="Implement the requested API endpoints and server logic.",
    ),
)

# ---------------------------------------------------------------------------
# Feature / Functionality rules
# ---------------------------------------------------------------------------

FEATURE_RULES: tuple[PatternRule, ...] = (
    PatternRule(
        key="contact_form",
        label="Contact form",
        pattern=r"\bcontact\s+form\b|\binquiry\s+form\b|\benquiry\s+form\b|\blead\s+form\b",
        category="functionality",
        description="A contact form is requested for user inquiries.",
        confirmed_explanation="The client explicitly requests a contact form.",
        exclusion_explanation="The client explicitly excludes a contact form from scope.",
        deliverable_title="Contact form",
        deliverable_description="Implement a working contact form with validation and submission handling.",
    ),
    PatternRule(
        key="authentication",
        label="User login & authentication",
        pattern=r"\b(?:login|log\s*in|sign\s*in|sign\s*up|user\s+auth(?:entication)?|authentication|user\s+accounts?|registration)\b",
        category="functionality",
        description="User login/authentication functionality is requested.",
        confirmed_explanation="The request explicitly includes user login or authentication.",
        exclusion_explanation="The client explicitly states that login/authentication must not be included.",
        deliverable_title="User login & authentication",
        deliverable_description="Implement user authentication and account access controls.",
    ),
    PatternRule(
        key="payment_integration",
        label="Payment integration",
        pattern=r"\b(?:online\s+payments?|payment\s+(?:integration|gateway|functionality|processing|system|checkout)|payments?|stripe|paypal|razorpay|checkout\s+payments?)\b",
        category="functionality",
        description="Payment processing functionality is requested.",
        confirmed_explanation="The client explicitly requests payment functionality.",
        exclusion_explanation="The client explicitly states that online payment integration must NOT be included in this project.",
        deliverable_title="Payment integration",
        deliverable_description="Integrate the requested payment processing workflow.",
    ),
    PatternRule(
        key="shopping_cart",
        label="Shopping cart",
        pattern=r"\b(?:shopping\s+cart|cart\s+functionality|add\s+to\s+cart|cart)\b",
        category="functionality",
        description="Shopping cart functionality is requested.",
        confirmed_explanation="The client explicitly asks for shopping cart functionality.",
        exclusion_explanation="The client explicitly excludes shopping cart functionality.",
        deliverable_title="Shopping cart",
        deliverable_description="Build shopping cart add/update/remove functionality.",
    ),
    PatternRule(
        key="product_catalog",
        label="Product catalog",
        pattern=r"\b(?:product\s+(?:catalog|catalogue|listing|listings|pages?)|products?\s+list|inventory)\b",
        category="functionality",
        description="Product catalog or listing functionality is requested.",
        confirmed_explanation="The request explicitly mentions a product catalog or product listings.",
        exclusion_explanation="The client explicitly excludes a product catalog.",
        deliverable_title="Product catalog",
        deliverable_description="Create structured product listing and detail views.",
    ),
    PatternRule(
        key="search",
        label="Search & filtering",
        pattern=r"\b(?:search\s+(?:bar|functionality|feature|filter)|search\s+and\s+filter|filtering|search)\b",
        category="functionality",
        description="Search or filtering functionality is requested.",
        confirmed_explanation="The client explicitly mentions search or filtering capabilities.",
        exclusion_explanation="The client explicitly excludes search/filtering functionality.",
        deliverable_title="Search & filtering",
        deliverable_description="Implement search and filtering across relevant content.",
    ),
    PatternRule(
        key="admin_panel",
        label="Admin panel",
        pattern=r"\b(?:admin\s+(?:panel|portal|dashboard|area|interface)|back-?office|management\s+panel)\b",
        category="functionality",
        description="An administrative panel is requested.",
        confirmed_explanation="The client explicitly requests an admin panel to manage content or users.",
        exclusion_explanation="The client explicitly excludes an admin panel.",
        deliverable_title="Admin panel",
        deliverable_description="Build an admin interface for managing records and settings.",
    ),
    PatternRule(
        key="booking",
        label="Booking / scheduling",
        pattern=r"\b(?:booking\s+(?:system|form|feature)?|appointment\s+(?:booking|scheduling)|scheduling|calendar\s+booking|reservations?)\b",
        category="functionality",
        description="Booking or appointment scheduling functionality is requested.",
        confirmed_explanation="The request explicitly asks for booking or scheduling capabilities.",
        exclusion_explanation="The client explicitly excludes booking/scheduling functionality.",
        deliverable_title="Booking / scheduling workflow",
        deliverable_description="Implement booking or appointment scheduling functionality.",
    ),
    PatternRule(
        key="cms",
        label="Content management (CMS)",
        pattern=r"\b(?:cms|content\s+management|blog(?:\s+(?:section|system|feature))?|edit\s+content)\b",
        category="functionality",
        description="Content management or blog functionality is requested.",
        confirmed_explanation="The client explicitly mentions a CMS or blog capability.",
        exclusion_explanation="The client explicitly excludes CMS/blog functionality.",
        deliverable_title="Content management setup",
        deliverable_description="Set up editable content or blog management.",
    ),
    PatternRule(
        key="notifications",
        label="Notifications / email alerts",
        pattern=r"\b(?:push\s+notifications?|email\s+(?:alerts?|notifications?)|sms\s+notifications?|notifications?)\b",
        category="functionality",
        description="Notifications or alert functionality is requested.",
        confirmed_explanation="The client explicitly asks for notifications or automated alerts.",
        exclusion_explanation="The client explicitly excludes notification functionality.",
        deliverable_title="Notification system",
        deliverable_description="Implement the requested notification or alert flows.",
    ),
    PatternRule(
        key="chat",
        label="Chat / messaging",
        pattern=r"\b(?:live\s+chat|chat\s*(?:bot|box|feature|system)?|messaging|direct\s+messages?)\b",
        category="functionality",
        description="Chat or messaging functionality is requested.",
        confirmed_explanation="The request explicitly includes chat or messaging.",
        exclusion_explanation="The client explicitly excludes chat/messaging functionality.",
        deliverable_title="Chat / messaging feature",
        deliverable_description="Implement chat or messaging functionality.",
    ),
    PatternRule(
        key="analytics",
        label="Analytics & reporting",
        pattern=r"\b(?:analytics|reporting|reports?\s+dashboard|tracking\s+metrics|usage\s+stats)\b",
        category="functionality",
        description="Analytics or reporting capabilities are requested.",
        confirmed_explanation="The client explicitly requests analytics or reporting.",
        exclusion_explanation="The client explicitly excludes analytics/reporting.",
        deliverable_title="Analytics & reporting",
        deliverable_description="Configure tracking and reporting views as specified.",
    ),
    PatternRule(
        key="multilingual",
        label="Multi-language support",
        pattern=r"\b(?:multi-?language|multilingual|multiple\s+languages|i18n|localization|localisation)\b",
        category="functionality",
        description="Multi-language support is requested.",
        confirmed_explanation="The request explicitly asks for multi-language support.",
        exclusion_explanation="The client explicitly excludes multi-language support.",
        deliverable_title="Multi-language support",
        deliverable_description="Add localisation support for the requested languages.",
    ),
    PatternRule(
        key="mobile_responsive",
        label="Responsive design",
        pattern=r"\b(?:mobile[- ]friendly|mobile[- ]responsive|responsive\s+(?:design|layout|website)|responsive)\b",
        category="design",
        description="Responsive layout across screen sizes is requested.",
        confirmed_explanation="The client explicitly requests a responsive or mobile-friendly layout.",
        exclusion_explanation="The client explicitly excludes mobile responsiveness from scope.",
        deliverable_title="Responsive layout",
        deliverable_description="Ensure layouts adapt cleanly across desktop, tablet, and mobile viewports.",
    ),
)

# ---------------------------------------------------------------------------
# Context / Purpose / Audience patterns
# ---------------------------------------------------------------------------

CONTEXT_RULES: tuple[PatternRule, ...] = (
    PatternRule(
        key="for_business",
        label="Intended for a business",
        pattern=r"\bfor\s+(?:my|our|a)\s+(?:small\s+)?(?:business|company|startup|agency|brand|firm|organisation|organization)\b",
        category="context",
        description="The deliverable is intended for a business.",
        confirmed_explanation="The request explicitly states that the project is for a business, though specific customer segments are not defined.",
    ),
    PatternRule(
        key="for_personal",
        label="Intended for personal use",
        pattern=r"\bfor\s+(?:my\s+personal|myself|personal\s+use|freelance\s+work)\b",
        category="context",
        description="The deliverable is intended for personal or freelance use.",
        confirmed_explanation="The request clearly specifies personal or freelance usage.",
    ),
)

SPECIFIC_AUDIENCE_PATTERNS: tuple[str, ...] = (
    r"\btarget(?:ed\s+at|\s+audience\s*(?:is|:))\s+[^.\n]+",
    r"\b(?:adults|users|customers|shoppers|buyers|people|audience|consumers|young\s+adults|professionals|students)\s+(?:aged|between\s+ages?|ages?)\s+\d{1,3}\s*(?:[-–—]|to)\s*\d{1,3}[^.\n]*",
    r"\b(?:for|aimed\s+at|serving)\s+(?:students|teachers|doctors|patients|customers|clients|developers|freelancers|designers|families|parents|teenagers|seniors|tourists|travelers|adults|shoppers|buyers|b2b\s+\w+|b2c\s+\w+|enterprise\s+\w+|small\s+businesses|local\s+customers|real\s+estate\s+agents|fitness\s+enthusiasts|restaurant\s+owners)\b",
)

# ---------------------------------------------------------------------------
# Content Provider & Acceptance Criteria patterns
# ---------------------------------------------------------------------------

CONTENT_PROVIDER_PATTERNS: tuple[str, ...] = (
    r"\b(?:i|we|our\s+team|the\s+client|client|you)\s+(?:will\s+)?(?:provide[sd]?|supply|supplies|supplied|send[s]?|write[s]?|create[sd]?)\s+(?:all\s+|the\s+|our\s+)?(?:logo|brand(?:ing)?|product\s+images?|product\s+descriptions?|content|copy|text|images?|photos?|assets?|videos?)[^.\n]*",
    r"\bcopywriting\s+(?:is\s+)?(?:included|provided|needed)\b",
    r"\bassets\s+(?:will\s+be\s+)?(?:provided|supplied|ready)\b",
    r"\busing\s+(?:our|my)\s+existing\s+(?:content|copy|assets|branding|logo|images)\b",
)

ACCEPTANCE_CRITERIA_PATTERNS: tuple[str, ...] = (
    r"\bacceptance\s+criteria\b",
    r"\bdefinition\s+of\s+done\b",
    r"\bapproved\s+(?:by|when|after)\b",
    r"\bsign[- ]?off\s+(?:by|process|criteria|when)\b",
    r"\bsuccess\s+(?:metric|criteria|is\s+measured)\b",
    r"\bpasses\s+(?:all\s+)?(?:tests|qa|review)\b",
    r"\bmeasurable\s+(?:goal|outcome|kpi)\b",
)

BUDGET_PATTERNS: tuple[str, ...] = (
    r"\$\s?\d[\d,]*(?:\.\d{1,2})?(?:\s*[kK])?",
    r"(?:USD|EUR|GBP|INR|Rs\.?|₹|€|£)\s?\d[\d,]*(?:\.\d{1,2})?(?:\s*[kK])?",
    r"\bbudget\s+(?:of|is|around|up\s+to)?\s*\$?\d[\d,]*(?:\s*[kK])?",
)

# ---------------------------------------------------------------------------
# Platform patterns (for mobile apps)
# ---------------------------------------------------------------------------

PLATFORM_PATTERNS: tuple[str, ...] = (
    r"\b(?:ios|iphone|ipad)\b",
    r"\bandroid\b",
    r"\bcross[- ]platform\b",
    r"\breact\s+native\b",
    r"\bflutter\b",
    r"\bswift\b",
    r"\bkotlin\b",
)

# ---------------------------------------------------------------------------
# Date / Timeline patterns
# ---------------------------------------------------------------------------

MONTH_NAMES = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)

EXPLICIT_DATE_PATTERNS: tuple[str, ...] = (
    rf"\b(?:by|before|deliver(?:ed|y)?(?:\s+it)?\s+by|launch(?:\s+by)?|deadline(?:\s*:|\s+is)?|due(?:\s+on|\s+by)?)\s+{MONTH_NAMES}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?\b",
    rf"\b{MONTH_NAMES}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?\b",
    r"\b(?:by|before|due|deadline(?:\s*:|\s+is)?)\s+\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b",
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b(?:in|within)\s+(?:\d+|one|two|three|four|five|six)\s+(?:days?|weeks?|months?)\b",
    r"\b(?:end\s+of\s+(?:the\s+)?(?:week|month|quarter|year|january|february|march|april|may|june|july|august|september|october|november|december))\b",
    r"\bQ[1-4]\s*\d{4}\b",
)

# ---------------------------------------------------------------------------
# Page count patterns
# ---------------------------------------------------------------------------

WORD_TO_NUM = {
    "one": 1,
    "single": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "twelve": 12,
}

PAGE_COUNT_PATTERNS: tuple[str, ...] = (
    r"\b(?:single|one|two|three|four|five|six|seven|eight|nine|ten|twelve|\d{1,3})[- ]page(?:s)?\b",
    r"\b(?:\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:total\s+)?pages\b",
)

# ---------------------------------------------------------------------------
# Vague-term rules
# ---------------------------------------------------------------------------

VAGUE_TERM_RULES: tuple[VagueTermRule, ...] = (
    VagueTermRule(
        key="modern",
        term_label="\"Modern\" visual style",
        pattern=r"\bmodern\b",
        category="design",
        explanation="\"Modern\" is subjective and does not define layout, typography, colour palette, or reference examples.",
        suggestion="Share 2–3 reference websites, brand guidelines, or specific style adjectives (e.g., editorial, minimalist, high-contrast).",
        question="What visual style do you envision for \"modern\" (e.g., reference sites, colours, or brand guidelines)?",
        question_category="Scope",
        priority="medium",
    ),
    VagueTermRule(
        key="quickly",
        term_label="\"Quickly\" timeline",
        pattern=r"\b(?:quickly|quick|asap|as\s+soon\s+as\s+possible|fast|urgent(?:ly)?|right\s+away|soon|in\s+no\s+time|rush)\b",
        category="timeline",
        explanation="No measurable deadline or target launch date is provided.",
        suggestion="Replace with a specific calendar date or milestone window (e.g., \"launch by March 15\" or \"MVP in 3 weeks\").",
        question="What is the exact target delivery date or launch window?",
        question_category="Delivery",
        priority="high",
    ),
    VagueTermRule(
        key="simple",
        term_label="\"Simple\" scope",
        pattern=r"\b(?:simple|basic|minimal|lightweight|easy|straightforward)\b",
        category="scope",
        explanation="\"Simple\" does not specify which screens, workflows, or edge cases are in scope versus excluded.",
        suggestion="List the exact screens, user actions, and core features required for version 1.",
        question="What does \"simple\" mean in terms of exact screens and essential v1 features?",
        question_category="Scope",
        priority="high",
    ),
    VagueTermRule(
        key="professional",
        term_label="\"Professional\" look & feel",
        pattern=r"\b(?:professional|clean|nice|attractive|sleek|cool|beautiful|polished|premium|stunning|great[- ]looking)\b",
        category="design",
        explanation="Subjective aesthetic wording does not give designers objective criteria to build against.",
        suggestion="Provide brand assets or examples of competitors whose design quality matches your expectations.",
        question="Are there existing brand guidelines or example sites that represent the look and feel you want?",
        question_category="Scope",
        priority="medium",
    ),
    VagueTermRule(
        key="user_friendly",
        term_label="\"User-friendly\" experience",
        pattern=r"\b(?:user[- ]friendly|intuitive|seamless|easy\s+to\s+use|smooth)\b",
        category="usability",
        explanation="Usability expectations are not linked to specific user journeys, accessibility standards, or devices.",
        suggestion="Specify key user flows (e.g., checkout in 3 steps) and target accessibility level (e.g., WCAG AA).",
        question="Which user flows are most critical, and are there accessibility requirements (e.g., WCAG AA)?",
        question_category="Acceptance Criteria",
        priority="medium",
    ),
    VagueTermRule(
        key="scalable",
        term_label="\"Scalable\" architecture",
        pattern=r"\b(?:scalable|robust|enterprise[- ]grade|high[- ]performance|future[- ]proof)\b",
        category="technical",
        explanation="Non-functional scale and performance targets are not quantified.",
        suggestion="Define expected traffic volume, concurrent users, and response-time targets.",
        question="What expected user traffic, data volume, or performance targets should the solution support?",
        question_category="Functionality",
        priority="medium",
    ),
    VagueTermRule(
        key="secure",
        term_label="\"Secure\" requirement",
        pattern=r"\b(?:secure|safe|protected|compliant)\b",
        category="technical",
        explanation="Security expectations are unspecific and do not mention standards, auth methods, or compliance needs.",
        suggestion="Specify required standards (e.g., HTTPS, OAuth/MFA, GDPR, PCI-DSS, role-based access).",
        question="Are there specific security standards, authentication methods, or compliance rules (e.g., GDPR, PCI) required?",
        question_category="Functionality",
        priority="high",
    ),
    VagueTermRule(
        key="affordable",
        term_label="\"Affordable\" budget",
        pattern=r"\b(?:affordable|cheap|low[- ]cost|budget[- ]friendly|reasonable\s+price)\b",
        category="budget",
        explanation="Cost expectations are subjective and do not provide a numeric range or ceiling.",
        suggestion="Share an approximate budget range so scope and trade-offs can be aligned.",
        question="What is the target budget range or upper limit for this project?",
        question_category="Scope",
        priority="medium",
    ),
    VagueTermRule(
        key="etc_open_ended",
        term_label="Open-ended feature list",
        pattern=r"\b(?:etc\.?|and\s+more|and\s+so\s+on|other\s+features|similar\s+features|everything\s+needed)\b",
        category="scope",
        explanation="Open-ended phrasing leaves additional requirements undefined and creates scope-creep risk.",
        suggestion="Replace open-ended lists with an explicit inventory of required features.",
        question="Can you replace open-ended phrases like \"etc.\" with the exact list of required features?",
        question_category="Scope",
        priority="high",
    ),
)

# ---------------------------------------------------------------------------
# Missing-field rules (checked conditionally by project context)
# ---------------------------------------------------------------------------

MISSING_FIELD_RULES: tuple[MissingFieldRule, ...] = (
    MissingFieldRule(
        key="page_count",
        title="Number of pages",
        category="scope",
        description="The total number of pages or primary views is not specified.",
        explanation="Page count directly drives design effort, content preparation, development timeline, and cost.",
        question="How many pages are required, and what are their titles (e.g., Home, About, Services, Contact)?",
        question_category="Scope",
        priority="high",
        deliverable_note="Page structure and sitemap (To be confirmed)",
    ),
    MissingFieldRule(
        key="platforms",
        title="Target platforms (iOS / Android)",
        category="scope",
        description="It is unclear whether the mobile app targets iOS, Android, or both.",
        explanation="Platform selection determines architecture, tooling, testing effort, and store submission requirements.",
        question="Should the mobile application support iOS, Android, or both platforms?",
        question_category="Scope",
        priority="high",
        deliverable_note="Target mobile platform build(s) (To be confirmed)",
    ),
    MissingFieldRule(
        key="required_functionality",
        title="Required functionality",
        category="functionality",
        description="Specific features and interactive capabilities are not defined.",
        explanation="Without listing concrete features (e.g., forms, search, accounts, integrations), scope cannot be accurately estimated.",
        question="Which features and user interactions are essential for launch?",
        question_category="Functionality",
        priority="high",
    ),
    MissingFieldRule(
        key="target_audience",
        title="Target audience",
        category="context",
        description="The specific end-users or customer segment are not described.",
        explanation="Knowing who will use the product informs layout, messaging, accessibility, and feature prioritization.",
        question="Who is the primary target audience (roles, needs, or customer segment)?",
        question_category="Scope",
        priority="medium",
    ),
    MissingFieldRule(
        key="content_provider",
        title="Content provider",
        category="responsibilities",
        description="It is not stated who will supply text copy, images, branding, and media assets.",
        explanation="Unclear content ownership is one of the most common causes of delivery delays.",
        question="Who will provide the text content, images, logo, and other media assets?",
        question_category="Responsibilities",
        priority="high",
    ),
    MissingFieldRule(
        key="delivery_date",
        title="Delivery date",
        category="timeline",
        description="No specific delivery date or milestone schedule is provided.",
        explanation="A concrete deadline is essential for resource planning, sprint scheduling, and launch readiness.",
        question="What is the expected delivery date or milestone schedule?",
        question_category="Delivery",
        priority="high",
    ),
    MissingFieldRule(
        key="acceptance_criteria",
        title="Acceptance criteria",
        category="acceptance",
        description="No definition of done or approval process is specified.",
        explanation="Acceptance criteria ensure both sides agree on how completion and quality will be verified.",
        question="How will project completion be reviewed and approved (acceptance criteria)?",
        question_category="Acceptance Criteria",
        priority="high",
    ),
)
