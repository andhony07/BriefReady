# BriefReady 3.0

**Tagline:** *From Unclear Briefs to Clear Project Blueprints.*

BriefReady is an intelligent project planning platform that transforms informal client requests (pasted text or uploaded PDF/DOCX/TXT documents) into structured, evidence-linked project briefs, 4-stage execution roadmaps, prioritised clarification questions, and exportable reports — with **deterministic rule-based NLP as the default baseline** and **optional free-tier AI enrichment**.

---

## Core Capabilities

- **Three Analysis Modes:**
  - `rule_based` *(default)* — Deterministic, zero-API-key NLP analysis (`fallback_used: false`, `provider_fallback_used: false`).
  - `hybrid` — Runs the deterministic baseline first, then enriches with compact, evidence-validated AI findings (`NVIDIA NIM` → `OpenRouter` free-only → `rule_based_nlp` fallback).
  - `ai` *(experimental on free-tier models)* — Full AI analysis with strict Pydantic validation, evidence guardrails, and automatic fallback.
- **4-Way Requirement Classification:** `Explicit`, `Excluded`, `Pending`, and `Inferred` — preserving exact source wording as evidence.
- **Negation & Context Intelligence:** Correctly separates valid exclusions (e.g., *"e-commerce without online payment"* → `Pending Clarification`, **not** a contradiction) from true contradictions (*"static site with no backend, including login and booking"* or *"include login … do not include login"*).
- **Clarification & Brief Refinement (Phase 5):** Versioned SQLite migrations, persistent clarification answers, and non-destructive brief refinement that preserves the original brief and every prior version.
- **Document Upload (In-Memory Only):** Drag-and-drop extraction for `PDF`, `DOCX`, and `TXT` (max 5 MB, strictly validated, never stored on disk).
- **Editable Project Blueprint:** 7-section editor with live Markdown preview, SQLite persistence, and `.MD` / `.PDF` / `.DOCX` exports.
- **4-Stage Roadmap & Task Provenance:** `Discovery & Scope`, `UX & Design`, `Core Build`, and `QA & Launch` with explicit phase dependencies and task classification (`inferred` tasks are never marked `confirmed`).
- **Light & Dark Theme:** Full Tailwind `dark` mode with midnight navy sidebar, indigo/violet accents, and persistent storage.

---

## Quick Start

See [SETUP.md](SETUP.md) for full local and production configuration instructions.

```bash
# Terminal 1 — Backend
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

---

## Documentation

- [SETUP.md](SETUP.md) — Local setup, free-tier AI provider env vars, and production config.
- [ARCHITECTURE.md](ARCHITECTURE.md) — BriefReady 3.0 system design, provider fallback, database migrations, and API reference.
- [TESTING.md](TESTING.md) — Backend suites (8), 22-brief NLP validation, live AI testing, and Playwright E2E guide (8 tests).
- [BRIEFREADY_3_ROADMAP.md](BRIEFREADY_3_ROADMAP.md) — Phased roadmap.
- [BRIEFREADY_3_ARCHITECTURE.md](BRIEFREADY_3_ARCHITECTURE.md) — AI provider & guardrails design.
- [AI_INTEGRATION_PLAN.md](AI_INTEGRATION_PLAN.md) — Evidence validation & cost-control design.
- [.env.example](.env.example) — Environment variable template (placeholders only).

---

## Known Limitations

- Full-schema `ai` mode is **experimental** on free-tier models: `nvidia/nemotron-3.5-lightning-30b-a3b` timed out on full `AnalyzeResponse` generation and `openrouter/free` returned malformed JSON on full-schema output, while both succeeded reliably in compact `hybrid` mode (~4.9s NVIDIA, ~7.6s OpenRouter failover). Strict Pydantic validation and evidence guardrails remain enabled.
- Vite emits a chunk-size warning (>500 kB; main bundle ~1.55 MB / 474 kB gzipped) due to `recharts`, `jspdf`, and `framer-motion`; runtime functionality is unaffected.
- Scanned/image-only PDFs without embedded text return a clear unreadable-text error (OCR is not bundled).
