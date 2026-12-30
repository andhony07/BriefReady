# BriefReady 3.0 — Setup & Configuration Guide

## Prerequisites

- **Python 3.11+** (tested on Python 3.12.10)
- **Node.js 18+** (tested on Node.js 24.18.0)

---

## Local Development Setup

### 1. Environment Variables

Copy `.env.example` to `backend/.env` if you want to enable optional free-tier AI providers. Without `backend/.env`, BriefReady runs cleanly using deterministic `rule_based` NLP.

`backend/app/config.py` explicitly loads `backend/.env` with `override=False`, so system environment variables always take precedence and launching Uvicorn works from either the project root or `backend/`.

### 2. Backend (FastAPI + SQLite)

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify health: `GET http://127.0.0.1:8000/api/health`  
Interactive docs: `http://127.0.0.1:8000/docs`

### 3. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## Environment Variables Reference

| Variable | Default | Purpose |
| --- | --- | --- |
| `BRIEFREADY_ALLOWED_ORIGINS` | localhost:5173,4173 | Comma-separated allowed frontend CORS origins (no wildcards). |
| `BRIEFREADY_DB_PATH` | `./briefready.db` | SQLite database path (use a persistent mounted volume in production). |
| `BRIEFREADY_NVIDIA_API_KEY` | *(empty)* | Server-side NVIDIA NIM API key (primary free AI provider). |
| `BRIEFREADY_NVIDIA_MODEL` | *(empty)* | Hosted NVIDIA NIM model ID (e.g., `nvidia/nemotron-3.5-lightning-30b-a3b`). |
| `BRIEFREADY_NVIDIA_BASE_URL` | `https://integrate.api.nvidia.com/v1` | NVIDIA NIM OpenAI-compatible base URL. |
| `BRIEFREADY_OPENROUTER_API_KEY` | *(empty)* | Server-side OpenRouter API key (secondary free-only AI provider). |
| `BRIEFREADY_OPENROUTER_MODEL` | `openrouter/free` | Must be `openrouter/free` or end in `:free`; paid models are rejected. |
| `BRIEFREADY_OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter API base URL. |
| `BRIEFREADY_LLM_TIMEOUT_SECONDS` | `20` | Per-provider request timeout. |
| `BRIEFREADY_LLM_MAX_RETRIES` | `1` | Bounded retry count per provider. |
| `BRIEFREADY_LLM_MAX_CONCURRENCY` | `4` | Max concurrent AI provider calls. |
| `BRIEFREADY_LLM_QUEUE_TIMEOUT_SECONDS` | `2` | Max wait for concurrency semaphore. |
| `BRIEFREADY_LLM_MAX_OUTPUT_TOKENS` | `1800` | Max completion tokens per AI request. |
| `BRIEFREADY_RATE_LIMIT_PER_MIN` | `15` | Per-IP AI/hybrid rate limit. |
| `BRIEFREADY_GLOBAL_AI_LIMIT_PER_MIN` | `60` | Global AI/hybrid rate limit. |
| `BRIEFREADY_TRUSTED_PROXIES` | *(empty)* | Comma-separated proxy IPs allowed to supply `X-Forwarded-For`. |
| `VITE_API_URL` | `/api` | Frontend API base URL (set to deployed backend URL in production). |

> Never prefix AI keys with `VITE_`. Never commit `backend/.env`.

---

## Production Configuration

### Backend Deployment (e.g., Render, Railway, Fly.io, Docker)

Start command:
```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Health check endpoint: `GET /api/health`

### Frontend Deployment (e.g., Vercel, Netlify, Cloudflare Pages)

- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- SPA fallback: rewrite unknown paths to `/index.html` (required for `react-router-dom`).

> Note: Public deployment has not been performed from this session.
