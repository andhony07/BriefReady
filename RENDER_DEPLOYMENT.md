# BriefReady 3.0 — Free Render Deployment Guide

This guide covers deploying BriefReady 3.0 as a **completely free demonstration deployment** from the `main` branch using [render.yaml](render.yaml) (or manually in the Render Dashboard).

> [!IMPORTANT]
> **Demo Deployment Notice — Temporary Storage & Cold Starts:**
> - This configuration uses Render's **Free** tier with **no persistent disk**.
> - SQLite uses the application's default path (`backend/briefready.db`) on the container's **ephemeral filesystem**.
> - **Analysis history, clarification answers, and refined versions are temporary** and may disappear whenever the backend sleeps, restarts, or redeploys.
> - Do not rely on this free deployment for permanent client records.
> - Free Web Services spin down after inactivity; expect an **approximately 1-minute cold start** on the first request after sleep.
> - Render's free tier includes **750 free instance hours per month** across free Web Services in a workspace.

---

## 1. Service Settings Summary

### Backend — Render Free Web Service (`briefready-api`)
| Setting | Value |
| --- | --- |
| **Branch** | `main` |
| **Root Directory** | `backend` |
| **Runtime** | Python (`3.12.10`) |
| **Plan** | **`free`** (no persistent disk) |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| **Health Check Path** | `/api/health` |

### Frontend — Render Free Static Site (`briefready-web`)
| Setting | Value |
| --- | --- |
| **Branch** | `main` |
| **Root Directory** | `frontend` |
| **Build Command** | `npm install && npm run build` |
| **Publish Directory** | `dist` |
| **SPA Rewrite Rule** | Source: `/*` → Destination: `/index.html` (`Rewrite`) |

---

## 2. How SQLite Works on the Free Tier

When `BRIEFREADY_DB_PATH` is not set, `backend/app/database.py` defaults to:

```text
backend/briefready.db
```

On startup, `init_db()` runs versioned, transactional migrations (`backend/app/migrations.py`) automatically so the app initializes cleanly even after the container resets.

Because no persistent disk is attached on the `free` plan, any data saved during a session lives only for the lifetime of that container instance.

---

## 3. Required Environment Variables

### Backend (`briefready-api`)
| Variable | Required | Value / Notes |
| --- | --- | --- |
| `BRIEFREADY_ALLOWED_ORIGINS` | Yes | Exact frontend URL, e.g. `https://briefready-web.onrender.com` (no trailing slash, **no wildcard `*`**). |
| `BRIEFREADY_NVIDIA_API_KEY` | Optional | Server-side NVIDIA NIM key. Leave empty for deterministic `rule_based` default. |
| `BRIEFREADY_NVIDIA_MODEL` | Optional | e.g. `nvidia/nemotron-3.5-lightning-30b-a3b` |
| `BRIEFREADY_OPENROUTER_API_KEY` | Optional | Server-side OpenRouter key. |
| `BRIEFREADY_OPENROUTER_MODEL` | Optional | `openrouter/free` or model ID ending in `:free` (paid models are rejected). |
| `BRIEFREADY_TOTAL_DEADLINE_SECONDS` | Recommended | `35` |
| `BRIEFREADY_MIN_PROVIDER_BUDGET_SECONDS` | Recommended | `2.5` |
| `BRIEFREADY_LLM_TIMEOUT_SECONDS` | Recommended | `20` |
| `BRIEFREADY_LLM_MAX_RETRIES` | Recommended | `1` |
| `BRIEFREADY_LLM_MAX_CONCURRENCY` | Recommended | `4` |
| `BRIEFREADY_LLM_QUEUE_TIMEOUT_SECONDS` | Recommended | `2` |
| `BRIEFREADY_LLM_MAX_OUTPUT_TOKENS` | Recommended | `1800` |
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

1. **Create & deploy Backend (`briefready-api`) first** on the `free` plan with optional AI keys.
2. Copy the assigned backend URL (e.g., `https://briefready-api.onrender.com`).
3. **Create & deploy Frontend (`briefready-web`)** with:
   - `VITE_API_URL=https://briefready-api.onrender.com/api`
   - Rewrite rule `/*` → `/index.html`
4. Copy the assigned frontend URL (e.g., `https://briefready-web.onrender.com`).
5. **Update Backend `BRIEFREADY_ALLOWED_ORIGINS`** to `https://briefready-web.onrender.com` (no trailing slash) and let the backend restart cleanly.
6. If you ever change `VITE_API_URL`, **redeploy the frontend** so Vite rebuilds the bundle with the updated value.

---

## 5. Post-Deployment Verification Checklist

1. **Backend health:** Open `https://<backend>.onrender.com/api/health` (allow ~1 minute if waking from sleep):
   - Confirm `"status": "ok"`, `"version": "3.0.0"`, `"database": "sqlite"`.
   - Confirm zero API keys or secrets appear in the JSON.
2. **CORS check:** From the frontend, verify Dashboard health badge shows online with zero browser CORS errors.
3. **SPA refresh check:** Navigate to `/dashboard`, `/history`, or `/roadmap` and reload the browser — verify no `404`.
4. **Core analysis workflow:** Submit a brief in `rule_based` mode (and `hybrid` mode if AI keys are configured).
5. **Session refinement check:** Save a clarification answer and refine to a new version (data persists during the active container lifetime).
6. **Upload & export check:** Upload a valid `.txt` brief and export `.md` / `.docx` / `.pdf`.

---

## 6. Upgrading to Persistent Storage Later

When you are ready for permanent SQLite history across sleeps, restarts, and redeploys:
1. Upgrade `briefready-api` from `plan: free` to `plan: starter` (or higher) in Render.
2. Add a **Persistent Disk** mounted at `/var/data` (`1 GB` or larger).
3. Set environment variable `BRIEFREADY_DB_PATH=/var/data/briefready.db`.
4. Redeploy `briefready-api`. Existing migrations in `backend/app/migrations.py` will initialize the persistent database automatically without code changes.
