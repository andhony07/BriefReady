# BriefReady 3.0 — Testing Guide

## 1. Backend Regression Suites (9 Suites)

Run from `backend/`:

```bash
cd backend
python test_analyzer.py
python validate_nlp.py
python test_providers.py
python test_phase2_metadata.py
python test_phase3_providers.py
python test_env_config.py
python test_phase4_hybrid.py
python test_phase5_db_refinement.py
python test_phase7_1_fixes.py
```

Covers:
- `test_analyzer.py` (9 tests): core NLP extraction, exclusions vs contradictions, duplicates, conditionals, uploads, and health check.
- `validate_nlp.py`: 81 assertions across 22 realistic client project briefs.
- `test_providers.py` (4 tests): `RuleBasedProvider` contract, exact output equivalence, registry extensibility, API compatibility.
- `test_phase2_metadata.py` (5 tests): `EngineMetadata` semantics, default `rule_based` mode, invalid mode handling.
- `test_phase3_providers.py` (12 mocked tests + 1 opt-in live test): NVIDIA → OpenRouter free-only → RuleBased fallback, rate limits, timeouts, paid model rejection, guardrails, prompt-injection serialization, concurrency limits.
- `test_env_config.py` (4 tests): explicit `backend/.env` loading, system env precedence, missing `.env` safety, no secret leakage.
- `test_phase4_hybrid.py` (8 tests): compact hybrid enrichment, unsupported/duplicate rejection, disagreement preserving deterministic exclusions, total request deadline enforcement.
- `test_phase5_db_refinement.py` (20 scenarios): fresh DB init, v2.2 migration, idempotency, rollback, metadata columns, versioning, clarification persistence, refinement, original brief preservation, restart persistence.
- `test_phase7_1_fixes.py` (6 tests): legitimate vs adversarial/quoted budget extraction, `provider_fallback_used` vs mode fallback (`fallback_used`) semantics, and `/api/health` `3.0.0` metadata consistency.

### Opt-In Live AI Provider Test

Only run when free-tier credentials are configured in `backend/.env`:

```bash
cd backend
RUN_LIVE_AI_TESTS=1 python test_phase3_providers.py
```

---

## 2. Frontend Type Check & Production Build

```bash
cd frontend
npx tsc --noEmit
npm run build
```

---

## 3. Playwright End-to-End Tests (8 Tests)

With both backend (`127.0.0.1:8000`) and frontend (`127.0.0.1:5173`) running:

```bash
cd frontend
npx playwright test
```

Verifies live (unmocked) integration plus targeted error-state mocks:
1. Landing page renders & screenshot capture
2. Navigation and Dashboard health check
3. Empty input validation & example selector
4. Full workflow: analysis → results → Requirements Explorer → Project Brief Editor & SQLite save → `.md` / `.pdf` / `.docx` downloads → Deliverables Checklist → Client Questions filter → Project Roadmap
5. Document upload validation (`.exe` rejected, `.txt` extracted)
6. Dark/light theme switching & mobile viewport (`390×844`)
7. Phase 6: Clarification persistence, brief refinement & version lineage (with exact-ID cleanup)
8. Phase 6: Clarification load failure disables inputs & Dashboard error never shows empty state (with `Retry` verification and exact-ID cleanup)
