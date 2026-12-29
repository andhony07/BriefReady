# BriefReady 2.2 — Setup & Deployment Guide

## Prerequisites

- **Python 3.11+** (tested on Python 3.12.10)
- **Node.js 18+** (tested on Node.js 24.18.0)

---

## Local Development Setup

### 1. Environment Variables

Copy `.env.example` as a reference. Local defaults work out of the box without creating `.env` files.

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

## Production Configuration

### Backend Deployment (e.g., Render, Railway, Fly.io, Docker)

Set the following environment variables on your backend host:

| Variable | Example | Purpose |
| --- | --- | --- |
| `BRIEFREADY_ALLOWED_ORIGINS` | `https://briefready.example.com` | Comma-separated allowed frontend origins (no wildcards). |
| `BRIEFREADY_DB_PATH` | `/var/data/briefready.db` | Path on a persistent mounted volume for SQLite history. |

Start command:
```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Health check endpoint: `GET /api/health`

### Frontend Deployment (e.g., Vercel, Netlify, Cloudflare Pages)

Set:

| Variable | Example | Purpose |
| --- | --- | --- |
| `VITE_API_URL` | `https://your-api.example.com/api` | Points frontend API calls to your deployed backend (no hardcoded localhost). |

Build settings:
- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- SPA fallback: configure host to rewrite unknown paths to `/index.html` (required for `react-router-dom`).

> Note: Public deployment has not been performed from this local session; all build and configuration files are prepared for deployment.
