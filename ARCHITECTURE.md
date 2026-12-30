# BriefReady 3.0 — Architecture

## High-Level Architecture

```text
Browser (React 18 + TypeScript + Vite + Tailwind)
  ├── react-router-dom (12 routes)
  ├── @tanstack/react-query (API caching, retries & health polling)
  ├── react-dropzone (PDF / DOCX / TXT upload)
  ├── recharts (Dashboard trends & Clarity donut)
  ├── jspdf (client-side PDF export)
  └── react-markdown (live brief preview)
          │
          ▼  HTTP / JSON  (VITE_API_URL or /api proxy)
FastAPI Backend (backend/app/main.py)
  ├── config.py           ── Explicit backend/.env loader (override=False)
  ├── Security headers middleware, env-driven CORS & rate limiter
  ├── providers/
  │     ├── orchestrator.py        (NVIDIA → OpenRouter free-only → RuleBased)
  │     ├── rule_based.py          (RuleBasedProvider wrapper)
  │     ├── nvidia_provider.py     (NVIDIA NIM adapter)
  │     ├── openrouter_provider.py (OpenRouter free-only adapter)
  │     ├── ai_base.py             (bounded timeouts, retries, concurrency)
  │     └── registry.py            (ProviderRegistry)
  ├── guardrails.py       ── Verbatim evidence & semantic alignment checks
  ├── hybrid_merger.py    ── Safe enrichment merging (deterministic baseline wins)
  ├── analyzer.py         ── Rule-based NLP orchestrator (rules/classifier/brief/questions/planning)
  ├── document_parser.py  ── In-memory pypdf / python-docx / TXT extraction
  ├── export_service.py   ── Server-side Markdown & DOCX generation
  ├── migrations.py       ── Versioned transactional SQLite migrations
  └── database.py         ── SQLite persistence, history, clarifications & versions
```

---

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service status, SQLite info, configured providers, fallback chain & default mode. |
| `GET` | `/api/examples` | Preset example briefs for live testing. |
| `POST` | `/api/analyze` | Analyses `request_text` with `analysis_mode` (`rule_based` \| `ai` \| `hybrid`) and optional SQLite save. |
| `POST` | `/api/upload` | Extracts text in memory from `.pdf`, `.docx`, or `.txt` (≤ 5 MB). |
| `GET` | `/api/history` | Lists saved analyses (`?search=...&limit=...`). |
| `GET` | `/api/history/{id}` | Retrieves a full saved analysis payload. |
| `PUT` | `/api/history/{id}` | Persists edits to `project_overview` and `deliverables`. |
| `DELETE` | `/api/history/{id}` | Deletes a single saved analysis. |
| `DELETE` | `/api/history` | Clears all saved analyses. |
| `GET` | `/api/projects/{project_id}/versions` | Lists all versions for a project (oldest to newest). |
| `GET` | `/api/projects/{project_id}/latest` | Retrieves the latest refined version for a project. |
| `GET` | `/api/analyses/{analysis_id}/clarifications` | Fetches persistent clarification questions & answered counts. |
| `PUT` | `/api/analyses/{analysis_id}/clarifications` | Saves or updates clarification answers. |
| `POST` | `/api/analyses/{analysis_id}/refine` | Creates a new version combining preserved original brief + answered clarifications. |
| `POST` | `/api/export/markdown` | Exports formatted `.md` report with sanitized filename. |
| `POST` | `/api/export/docx` | Exports structured `.docx` report with sanitized filename. |

---

## Security Controls

- **Upload Safety:** Strict extension allowlist (`.pdf`, `.docx`, `.txt`), bounded stream read (`MAX_UPLOAD_BYTES + 1`, max 5 MB), `os.path.basename` normalization, zero disk persistence, encrypted PDF rejection, and graceful corrupt-file errors.
- **SQLite Safety:** Parameterized SQL queries across all operations, foreign keys, and transactional versioned migrations.
- **HTTP Hardening:** Env-driven CORS allowlist (`allow_credentials=False`, restricted methods/headers), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Permissions-Policy`.
- **AI Safety:** Server-side-only keys, free-only OpenRouter enforcement, bounded timeouts/retries/concurrency, per-IP and global rate limiting, safe trusted-proxy handling for `X-Forwarded-For`, strict Pydantic validation, and evidence guardrails rejecting fabricated/unrelated claims.
- **Export Safety:** Strict filename slug sanitization (`_safe_filename_slug`) preventing header injection or path traversal.
- **Validation:** Pydantic enforces request size limits and rejects empty/trivial requests with HTTP `422`.
