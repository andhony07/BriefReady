# BriefReady 3.0 — Target Architecture (Revised)

> **Guiding Principle:** Upgrade BriefReady 2.2 *in place*. Preserve all existing v2.2 API response fields, frontend functionality, and stored SQLite records. The first real LLM adapter is scoped **strictly to the OpenAI API**; deterministic rule-based NLP remains the default baseline and automatic fallback.

---

## 1. System Overview

```text
React 18 + TypeScript + Tailwind (unchanged stack)
  ├── Never holds API keys or secrets
  ├── Reads real engine status from GET /api/health
  └── EngineBadge distinguishes requested_mode vs. effective_mode & fallback_used
            │
            ▼  JSON over HTTPS (VITE_API_URL)
FastAPI Backend (backend/app/)
  ├── main.py             (routes, CORS, security headers, trusted-proxy rate/quota limits)
  ├── models.py           (v2.2 fields preserved + optional EngineMetadata)
  ├── analysis_service.py (mode routing, semaphore concurrency cap, fallback orchestration)
  ├── providers/
  │     ├── base.py             (AnalysisProvider Protocol / ABC)
  │     ├── registry.py         (reads env vars; registers RuleBasedProvider + optional OpenAIProvider)
  │     ├── rule_based.py       (wraps existing analyzer.py — zero behavior change)
  │     └── openai_provider.py  (Phase 3: OpenAI API only — bounded httpx client)
  ├── guardrails.py       (strict rejection of unsupported explicit/excluded claims, schema gate)
  ├── hybrid_merger.py    (Phase 4: deterministic anchor + validated OpenAI enrichments)
  ├── database.py         (Phase 5: non-destructive SQLite migration + history CRUD)
  ├── document_parser.py  (unchanged in-memory PDF/DOCX/TXT extractor)
  └── export_service.py   (unchanged MD/DOCX export + metadata header)
```

---

## 2. Backward Compatibility & Mode Semantics

All existing v2.2 endpoints, methods, and response keys remain preserved. `EngineMetadata` is strictly additive:

```python
AnalysisMode = Literal["rule_based", "hybrid", "ai"]

class EngineMetadata(BaseModel):
    requested_mode: AnalysisMode = "rule_based"
    effective_mode: AnalysisMode = "rule_based"
    provider: str = "rule_based_nlp"
    model: Optional[str] = None
    fallback_used: bool = False
    fallback_reason: Optional[str] = None
    evidence_verified_count: int = 0
    evidence_rejected_count: int = 0
    latency_ms: int = 0
```

### Exact `requested_mode`, `effective_mode`, and `fallback_used` Rules
| User Request | Server State | `requested_mode` | `effective_mode` | `fallback_used` |
| --- | --- | --- | --- | --- |
| `rule_based` | Any | `rule_based` | `rule_based` | **`false`** |
| `ai` | OpenAI succeeds | `ai` | `ai` | **`false`** |
| `ai` | OpenAI unconfigured / fails | `ai` | `rule_based` | **`true`** |
| `hybrid` | OpenAI enriches deterministic baseline | `hybrid` | `hybrid` | **`false`** |
| `hybrid` | OpenAI unconfigured / fails | `hybrid` | `rule_based` | **`true`** |

Every `POST /api/analyze` response includes both `requested_mode` and `effective_mode` so clients never confuse what was asked for with what actually ran.

---

## 3. Provider Scope & Bounded HTTP Execution

- **First real provider:** `OpenAIProvider` scoped **solely to the OpenAI API**. No compatibility claims are made for other providers until individual adapters are implemented and tested.
- **Bounded HTTP client (`httpx.AsyncClient`):**
  - Explicit timeouts: `connect=5.0s`, `read=BRIEFREADY_LLM_TIMEOUT_SECONDS` (default `20.0s`), `write=5.0s`, `pool=5.0s`.
  - Request cancellation propagates cleanly if the client disconnects.
  - Bounded retries: max `BRIEFREADY_LLM_MAX_RETRIES` (default `1`) with exponential backoff + jitter, strictly for transient network errors or HTTP `429`/`502`/`503`/`504` (never retrying `400`/`401`/`403`/`422`).
  - Concurrency cap: process-wide `asyncio.Semaphore(BRIEFREADY_LLM_MAX_CONCURRENCY)` (default `4`) prevents worker/quota saturation; requests that cannot acquire a slot within `BRIEFREADY_LLM_QUEUE_TIMEOUT_SECONDS` (default `2.0s`) fall back safely to `RuleBasedProvider`.

---

## 4. Strengthened Guardrails & Evidence Validation (`guardrails.py`)

Every OpenAI output passes these checks **before** merging, returning, or saving:
1. **Strict Schema Gate:** Parse into validated Pydantic models; reject unknown enum values, oversized arrays, or unexpected types.
2. **Two-Part Evidence Verification (Substring + Alignment):**
   - Step A: Verify `item.evidence` appears verbatim (case-insensitive normalized whitespace) in `original_request`.
   - Step B: Verify **semantic/keyword alignment** between the requirement claim (`title` + `description`) and its quoted `evidence` (e.g., reject a claim like *"Payment integration"* whose quote is merely *"Build a website"*).
   - **Action on failure:** **Reject and drop** unsupported `explicit` or `excluded` requirements outright rather than silently downgrading fabricated claims into the brief. Increment `evidence_rejected_count`.
3. **Exclusion Protection:** Deterministic `excluded` items from `RuleBasedProvider` can never be overturned or converted into deliverables by AI output.
4. **No Invented Deadlines or Commitments:** If no explicit date/duration exists in `original_request`, enforce `delivery_date = "To be confirmed."` and roadmap timing labels `"Timeline: To be confirmed."`.
5. **Inferred Task Safety:** Any task with `classification != "explicit"` is forced to `status = "to_be_confirmed"`.

---

## 5. Non-Destructive SQLite Migration (Phase 5)

Existing `analyses` columns and all v2.2 records stay untouched. On startup, `init_db()` inspects `PRAGMA table_info(analyses)` and appends only missing columns:
- `requested_mode TEXT DEFAULT 'rule_based'`
- `effective_mode TEXT DEFAULT 'rule_based'`
- `provider_name TEXT DEFAULT 'rule_based_nlp'`
- `fallback_used INTEGER DEFAULT 0`
- `parent_analysis_id TEXT`
