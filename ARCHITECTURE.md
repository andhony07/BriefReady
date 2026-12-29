# BriefReady 2.2 — Architecture

## High-Level Architecture

```text
Browser (React 18 + TypeScript + Vite + Tailwind)
  ├── react-router-dom (12 routes)
  ├── @tanstack/react-query (API caching & health polling)
  ├── react-dropzone (PDF / DOCX / TXT upload)
  ├── recharts (Dashboard trends & Clarity donut)
  ├── jspdf (client-side PDF export)
  └── react-markdown (live brief preview)
          │
          ▼  HTTP / JSON  (VITE_API_URL or /api proxy)
FastAPI Backend (backend/app/main.py)
  ├── Security headers middleware + env-driven CORS
  ├── document_parser.py  ── In-memory pypdf / python-docx / TXT extraction
  ├── analyzer.py         ── Rule-based NLP orchestrator
  │     ├── rules.py             (declarative lexicons)
  │     ├── classifier.py        (clause split, negation & conditional windows)
  │     ├── brief_generator.py   (7-section brief & deliverables checklist)
  │     ├── question_generator.py (impact-prioritised client questions)
  │     └── planning.py          (conflicts vs tensions, tasks, roadmap, tech stack)
  ├── export_service.py   ── Server-side Markdown & DOCX generation
  └── database.py         ── SQLite persistence (BRIEFREADY_DB_PATH)
```

---

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service status, version, SQLite & engine metadata. |
| `GET` | `/api/examples` | Preset example briefs for live testing. |
| `POST` | `/api/analyze` | Analyses `request_text` and optionally saves to SQLite. |
| `POST` | `/api/upload` | Extracts text in memory from `.pdf`, `.docx`, or `.txt` (≤ 5 MB). |
| `GET` | `/api/history` | Lists saved analyses (`?search=...&limit=...`). |
| `GET` | `/api/history/{id}` | Retrieves a full saved analysis payload. |
| `PUT` | `/api/history/{id}` | Persists edits to `project_overview` and `deliverables`. |
| `DELETE` | `/api/history/{id}` | Deletes a single saved analysis. |
| `DELETE` | `/api/history` | Clears all saved analyses. |
| `POST` | `/api/export/markdown` | Exports formatted `.md` report with sanitized filename. |
| `POST` | `/api/export/docx` | Exports structured `.docx` report with sanitized filename. |

---

## Security Controls

- **Upload Safety:** Strict extension allowlist (`.pdf`, `.docx`, `.txt`), bounded stream read (`MAX_UPLOAD_BYTES + 1`, max 5 MB), `os.path.basename` normalization, zero disk persistence, encrypted PDF rejection, and graceful corrupt-file errors.
- **SQLite Safety:** Parameterized SQL queries across all operations (zero string interpolation).
- **HTTP Hardening:** Env-driven CORS allowlist (`allow_credentials=False`, restricted methods/headers), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Permissions-Policy`.
- **Export Safety:** Strict filename slug sanitization (`_safe_filename_slug`) preventing header injection or path traversal.
- **Validation:** Pydantic enforces request size limits (`max_length=20000`) and rejects empty/trivial requests with HTTP `422`.
