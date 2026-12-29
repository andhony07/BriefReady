# BriefReady 2.2

**Tagline:** *From Unclear Briefs to Clear Project Blueprints.*

BriefReady is an intelligent project planning platform that transforms informal client requests (pasted text or uploaded PDF/DOCX/TXT documents) into structured, evidence-linked project briefs, 4-stage execution roadmaps, prioritised clarification questions, and exportable reports — with **zero paid AI APIs or API keys required**.

---

## Core Capabilities

- **4-Way Requirement Classification:** `Explicit`, `Excluded`, `Pending`, and `Inferred` — preserving exact source wording as evidence.
- **Negation & Context Intelligence:** Correctly separates valid exclusions (e.g., *"e-commerce without online payment"* → `Pending Clarification`, **not** a contradiction) from true contradictions (*"static site with no backend, including login and booking"* or *"include login … do not include login"*).
- **Document Upload (In-Memory Only):** Drag-and-drop extraction for `PDF`, `DOCX`, and `TXT` (max 5 MB, strictly validated, never stored on disk).
- **Editable Project Blueprint:** 7-section editor with live Markdown preview, SQLite persistence, and `.MD` / `.PDF` / `.DOCX` exports.
- **4-Stage Roadmap & Task Provenance:** `Discovery & Scope`, `UX & Design`, `Core Build`, and `QA & Launch` with explicit phase dependencies and task classification (`inferred` tasks are never marked `confirmed`).
- **Light & Dark Theme:** Full Tailwind `dark` mode with midnight navy sidebar and indigo/violet accents.

---

## Quick Start

See [SETUP.md](SETUP.md) for full local and production deployment instructions.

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

- [SETUP.md](SETUP.md) — Local setup, environment variables, and production deployment.
- [ARCHITECTURE.md](ARCHITECTURE.md) — System design, NLP pipeline, database schema, and API reference.
- [TESTING.md](TESTING.md) — Backend unit tests, 22-brief NLP validation suite, and Playwright E2E guide.
- [.env.example](.env.example) — Environment variable template (no secrets).

---

## Known Limitations

- Core NLP uses deterministic rule-based pattern matching (optional hybrid LLM env vars `BRIEFREADY_LLM_PROVIDER` / `BRIEFREADY_LLM_API_KEY` are supported as metadata hooks only).
- Vite emits a chunk-size warning (>500 kB) in production builds due to `recharts`, `jspdf`, and `framer-motion`; runtime functionality is unaffected.
- Scanned/image-only PDFs without embedded text return a clear unreadable-text error (OCR is not bundled).
