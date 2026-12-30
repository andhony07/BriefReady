# BriefReady 3.0 — Phased Roadmap & Upgrade Audit (Revised)

>*Status:** Architecture Review Corrections Applied — Waiting for Phase 1 Approval.
>**Baseline:** BriefReady 2.2 (`81/81` NLP validation assertions, `9/9` backend tests, `6/6` Playwright E2E tests, clean `tsc && vite build`).
>**Preservation Guarantee:** All existing v2.2 API response fields, frontend functionality, and stored SQLite analysis records are preserved.

---

## 1. Current Baseline Audit (BriefReady 2.2)

### Strengths to Preserve
- Strict evidence-first contract (`evidence` quotes original wording verbatim).
- 4-way classification (`explicit`, `excluded`, `pending`, `inferred` — inferred tasks never marked `confirmed`).
- Issue distinction (`contradiction`, `scope_tension`, `missing_clarification`).
- Zero-key deterministic baseline requiring no external API credentials.
- Parameterized SQLite persistence (`analyses` table) and Markdown / PDF / DOCX exports.
- Hardened API surface (env-driven CORS, security headers, bounded 5 MB in-memory uploads, sanitized export filenames).

### Identified Limitations of Deterministic NLP Pipeline
1. **Unseen Vocabulary / Paraphrasing:** Static regex rules miss domain synonyms not enumerated in `rules.py`.
2. **Cross-Sentence Coreference:** `classifier.py` cannot resolve references across sentences (*"Include inventory sync. Exclude that for v1."*).
3. **Nuanced Implicit Conflicts:** Only hardcoded contradiction patterns are detected.
4. **Static Question Templates:** `question_generator.py` uses fixed templates rather than domain-tailored questions.
5. **No Iterative Brief Refinement:** Client replies cannot yet be merged back into a saved analysis revision.
6. **Single-Table Telemetry:** `analyses` does not yet track `requested_mode`, `effective_mode`, `provider_name`, `fallback_used`, or `parent_analysis_id`.
7. **No Multi-Layer Cost/Abuse Protection:** Needed before exposing any paid OpenAI-backed endpoint publicly.

---

## 2. Approved 7-Phase Implementation Sequence

### Phase 1 — Provider Abstraction and Deterministic Wrapper
- Create `backend/app/providers/` (`base.py`, `rule_based.py`, `registry.py`).
- Wrap existing `analyze_request()` inside `RuleBasedProvider` with zero behavior change.
- **Exit Criteria:** `81/81` NLP assertions and `9/9` backend tests pass identically.

### Phase 2 — Engine Metadata and Backward-Compatible API Contracts
- Add `EngineMetadata` (`requested_mode`, `effective_mode`, `provider`, `model`, `fallback_used`, `fallback_reason`, `evidence_verified_count`, `evidence_rejected_count`, `latency_ms`) as an optional additive field on `AnalyzeResponse`.
- Extend `GET /api/health` with safe server-reported engine availability (never returning secrets).
- Enforce exact semantics:
  - When user requests `rule_based` → `requested_mode="rule_based"`, `effective_mode="rule_based"`, `fallback_used=false`.
  - When user requests `ai` or `hybrid` and server falls back → `requested_mode="ai"|"hybrid"`, `effective_mode="rule_based"`, `fallback_used=true`.
- Keep AI modes hidden/disabled in the UI until Phase 3/6.
- **Exit Criteria:** Contract tests confirm 100% v2.2 backward compatibility and exact `fallback_used` semantics.

### Phase 3 — Real OpenAI Integration and Guardrails
- Implement `OpenAIProvider` scoped **strictly to the OpenAI API** (no claims of compatibility with other providers until separate adapters are built and tested).
- Add bounded HTTP execution (`httpx` connect/read/write/pool timeouts, cancellation, bounded transient retry with jitter, `asyncio.Semaphore` concurrency cap).
- Add `guardrails.py`:
  - Strict Pydantic schema validation.
  - Verbatim substring check **plus** requirement-to-evidence alignment check (reject unsupported `explicit` / `excluded` items outright instead of silently downgrading fabricated claims).
  - Structural separation & safe JSON serialization of untrusted client input (not relying on XML delimiter tags as the security boundary).
- **Exit Criteria:** Unit tests verify timeouts, cancellation, retries, concurrency limits, fabricated claim rejection, and safe fallback. Opt-in live OpenAI test gated behind `RUN_LIVE_OPENAI_TESTS=1`.

### Phase 4 — Hybrid Analysis and Enrichment
- Implement `hybrid_merger.py`: deterministic NLP runs first as the ground-truth anchor; validated OpenAI outputs enrich paraphrased requirements, nuanced contradictions, and tailored questions without overwriting deterministic exclusions.
- Expose optional `analysis_mode` (`"rule_based" | "hybrid" | "ai"`) on `POST /api/analyze`.
- **Exit Criteria:** Hybrid tests confirm deterministic exclusions are never dropped and `effective_mode` / `fallback_used` accurately reflect execution.

### Phase 5 — Database Migration and Brief Refinement
- Non-destructive `ALTER TABLE` migration in `database.py` adding `requested_mode`, `effective_mode`, `provider_name`, `fallback_used`, and `parent_analysis_id`.
- Preserve all existing v2.2 SQLite records intact.
- Add `POST /api/history/{id}/refine` to record linked follow-up revisions when client answers arrive.

### Phase 6 — Frontend Transparency and Security
- Display real server-reported engine availability from `GET /api/health` (zero API keys in frontend).
- Enable AI/Hybrid selector **only** when the backend reports `configured: true` for OpenAI.
- Render clear `EngineBadge` (`Rule-Based`, `OpenAI`, `Hybrid`, or `Fallback Active`) showing `requested_mode` vs. `effective_mode` when they differ.
- Enforce multi-layer rate/quota/token limits and trusted-proxy IP extraction on the backend.

### Phase 7 — Full Regression and Release Validation
- Run `python backend/validate_nlp.py`, `python backend/test_analyzer.py`, `python backend/test_providers.py`, `npx tsc --noEmit`, `npm run build`, and `npx playwright test`.
- Inspect updated screenshots and publish release notes.
