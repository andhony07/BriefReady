# BriefReady 3.0 — Render Deployment Guide

This guide covers deploying BriefReady 3.0 from the `main` branch using [render.yaml](render.yaml) (or manually in the Render Dashboard).

---

## 1. Service Settings Summary

### Backend — Render Web Service (`briefready-api`)
| Setting | Value |
| --- | --- |
| **Branch** | `main` |
| **Root Directory** | `backend` |
| **Runtime** | Python (`3.12.10`) |
| **Plan** | `starter` (required for Persistent Disks) |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| **Health Check Path** | `/api/health` |
| **Persistent Disk** | Name: `briefready-sqlite-data`, Mount Path: `/var/data`, Size: `1 GB` |

### Frontend — Render Static Site (`briefready-web`)
| Setting | Value |
| --- | --- |
| **Branch** | `main` |
| **Root Directory** | `frontend` |
| **Build Command** | `npm install && npm run build` |
| **Publish Directory** | `dist` |
| **SPA Rewrite Rule** | Source: `/*` → Destination: `/index.html` (`Rewrite`) |

---

## 2. Persistent SQLite Disk Configuration

Render Web Service containers use ephemeral filesystems that reset on every deploy or restart. To keep analysis history, versions, and clarification answers intact:
1. Attach a Persistent Disk mounted at **`/var/data`** (`1 GB` minimum).
2. Set **`BRIEFREADY_DB_PATH=/var/data/briefready.db`**.
3. On startup, `init_db()` runs versioned, transactional migrations (`backend/app/migrations.py`) idempotently without overwriting or deleting existing records.

> **Note:** On Render Free Web Services, persistent disks are unavailable; use `starter` or higher for persistent SQLite storage.

---

## 3. Required Environment Variables

### Backend (`briefready-api`)
| Variable | Required | Value / Notes |
| --- | --- | --- |
| `BRIEFREADY_DB_PATH` | Yes | `/var/data/briefready.db` |
| `BRIEFREADY_ALLOWED_ORIGINS` | Yes | Exact frontend URL, e.g. `https://briefready-web.onrender.com` (no trailing slash, **no wildcard `*`**). |
| `BRIEFREADY_NVIDIA_API_KEY` | Optional | Server-side NVIDIA NIM key. Leave empty for `rule_based` default. |
| `BRIEFREADY_NVIDIA_MODEL` | Optional | e.g. `nvidia/nemotron-3.5-lightning-30b-a3b` |
| `BRIEFREADY_OPENROUTER_API_KEY` | Optional | Server-side OpenRouter key. |
| `BRIEFREADY_OPENROUTER_MODEL` | Optional | `openrouter/free` or model ID ending in `:free` (paid models are rejected). |
| `BRIEFREADY_TOTAL_DEADLINE_SECONDS` | Recommended | `35` |
| `BRIEFREADY_LLM_TIMEOUT_SECONDS` | Recommended | `20` |
| `BRIEFREADY_RATE_LIMIT_PER_MIN` | Recommended | `15` |
| `BRIEFREADY_GLOBAL_AI_LIMIT_PER_MIN` | Recommended | `60` |
| `BRIEFREADY_TRUSTED_PROXIES` | Optional | Comma-separated proxy IPs if you want `X-Forwarded-For` trusted for per-IP rate limiting. |

### Frontend (`briefready-web`)
| Variable | Required | Value / Notes |
| --- | --- | --- |
| `VITE_API_URL` | Yes | Full backend API base **including `/api`**, e.g. `https://briefready-api.onrender.com/api` |

> Never prefix AI keys with `VITE_`. Never commit `backend/.env`.

---

## 4. Recommended Deployment Order

1. **Create & deploy Backend (`briefready-api`) first** with Persistent Disk (`/var/data`), `BRIEFREADY_DB_PATH=/var/data/briefready.db`, and optional AI keys.
2. Copy the assigned backend URL (e.g., `https://briefready-api.onrender.com`).
3. **Create & deploy Frontend (`briefready-web`)** with:
   - `VITE_API_URL=https://briefready-api.onrender.com/api`
   - Rewrite rule `/*` → `/index.html`
4. Copy the assigned frontend URL (e.g., `https://briefready-web.onrender.com`).
5. **Update Backend `BRIEFREADY_ALLOWED_ORIGINS`** to `https://briefready-web.onrender.com` (no trailing slash) and let the backend restart cleanly.
6. Note: if you ever change `VITE_API_URL`, **redeploy the frontend** so Vite rebuilds the bundle with the updated value.

---

## 5. Post-Deployment Verification Checklist

1. **Backend health:** Open `https://<backend>.onrender.com/api/health`:
   - Confirm `"status": "ok"`, `"version": "3.0.0"`, `"database": "sqlite"`.
   - Confirm zero API keys or secrets appear in the JSON.
2. **CORS check:** From the frontend, verify Dashboard health badge shows online with zero browser CORS errors.
3. **SPA refresh check:** Navigate to `/dashboard`, `/history`, or `/roadmap` and reload the browser — verify no `404`.
4. **Core analysis workflow:** Submit a brief in `rule_based` mode (and `hybrid` mode if AI keys are configured).
5. **Persistence check:** Save a clarification answer, refine to a new version, then restart the backend service in Render and confirm history & versions persist from `/var/data/briefready.db`.
6. **Upload & export check:** Upload a valid `.txt` brief and export `.md` / `.docx` / `.pdf`.
