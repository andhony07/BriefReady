# BriefReady 3.0 — AI Integration & Security Plan (Revised)

> **Scope & Honesty Guarantee:** Phase 3 targets the **OpenAI API only**. No other provider compatibility is claimed until separate adapters are built and tested. BriefReady never exposes API keys in frontend code, never hardcodes credentials, and never fabricates mock AI responses.

---

## 1. Environment Variables (Server-Side Only)

No secret variable may ever use the `VITE_` prefix. All AI variables stay optional and blank by default:

| Variable | Default | Required | Purpose |
| --- | --- | --- | --- |
| `BRIEFREADY_DEFAULT_MODE` | `rule_based` | No | Default analysis mode (`rule_based`, `hybrid`, `ai`). |
| `BRIEFREADY_OPENAI_API_KEY` | *(empty)* | Only for OpenAI | OpenAI API secret key (server-side only). |
| `BRIEFREADY_OPENAI_MODEL` | *(empty)* | Only for OpenAI | Explicit OpenAI model identifier configured by operator. |
| `BRIEFREADY_LLM_TIMEOUT_SECONDS` | `20` | No | Read timeout per OpenAI request (`5`–`60` s). |
| `BRIEFREADY_LLM_MAX_RETRIES` | `1` | No | Max retries for transient HTTP `429`/`5xx`. |
| `BRIEFREADY_LLM_MAX_CONCURRENCY` | `4` | No | `asyncio.Semaphore` limit for simultaneous OpenAI calls. |
| `BRIEFREADY_LLM_QUEUE_TIMEOUT_SECONDS` | `2` | No | Max wait to acquire concurrency slot before falling back. |
| `BRIEFREADY_OPENAI_MAX_OUTPUT_TOKENS` | `1800` | No | Hard cap on OpenAI response tokens per request. |
| `BRIEFREADY_RATE_LIMIT_PER_MIN` | `15` | No | Per-IP rate limit for AI/hybrid `/api/analyze` calls. |
| `BRIEFREADY_GLOBAL_AI_LIMIT_PER_MIN` | `60` | No | Global server-wide AI/hybrid request cap per minute. |
| `BRIEFREADY_TRUSTED_PROXIES` | *(empty)* | Behind proxy | Comma-separated trusted proxy IPs allowed to set `X-Forwarded-For`. |

---

## 2. Prompt-Injection Defense (Defense in Depth)

- **Delimiter tags are NOT treated as a security boundary.**
- Use **structured message separation**:
  - `system` role holds immutable instructions and output schema rules.
  - `user` role receives client content safely JSON-serialized inside a structured object (e.g., `{"client_request": "<escaped text>"}`) — never concatenated directly into system instructions.
- Use OpenAI **Structured Outputs / JSON Schema** mode to constrain response shape.
- Treat all model output as **untrusted input**: enforce Pydantic validation, two-part evidence verification (verbatim substring + claim-to-quote alignment with **rejection** of unsupported claims), and deterministic exclusion protection in `guardrails.py`.

---

## 3. Cost-Abuse & Operational Controls

1. **Per-IP Rate Limit:** Sliding-window limiter (`BRIEFREADY_RATE_LIMIT_PER_MIN`).
2. **Global Quota Cap:** Hard process-wide cap (`BRIEFREADY_GLOBAL_AI_LIMIT_PER_MIN`) preventing distributed cost spikes.
3. **Output Token Cap:** Explicit `max_output_tokens` (`BRIEFREADY_OPENAI_MAX_OUTPUT_TOKENS`, default `1800`).
4. **Input Size Limit:** Existing Pydantic `max_length=20000` check rejects oversized requests with HTTP `422` **before** calling OpenAI.
5. **Safe Trusted-Proxy Handling:** Ignore `X-Forwarded-For` unless the direct peer IP matches `BRIEFREADY_TRUSTED_PROXIES`; otherwise use the socket peer IP to prevent header-spoofing rate-limit bypass.
6. **Concurrency Cap:** `asyncio.Semaphore` + short queue timeout prevents unbounded hanging requests.

---

## 4. Error Handling, Timeouts & Fallback Matrix

| Condition | Backend Action | `effective_mode` | `fallback_used` |
| --- | --- | --- | --- |
| User requests `rule_based` | Run `RuleBasedProvider` directly | `rule_based` | **`false`** |
| OpenAI unconfigured for `ai`/`hybrid` | Skip network call immediately | `rule_based` | **`true`** |
| Timeout / client cancellation | Cancel request cleanly; release semaphore | `rule_based` | **`true`** |
| Concurrency slot timeout | Skip queued OpenAI call | `rule_based` | **`true`** |
| HTTP `401`/`403` | Log generic config error (never key value) | `rule_based` | **`true`** |
| HTTP `429`/`5xx` after bounded retry | Abort retries cleanly | `rule_based` | **`true`** |
| Malformed JSON / Pydantic failure | Discard payload | `rule_based` | **`true`** |
| Unsupported `explicit`/`excluded` claim | **Reject & drop item** in `guardrails.py` | `ai`/`hybrid` | **`false`** (valid subset retained; `evidence_rejected_count` incremented) |

---

## 5. Testing Strategy

1. **Deterministic Regression (existing — must remain green):**
   - `python backend/validate_nlp.py` (`81/81`)
   - `python backend/test_analyzer.py` (`9/9`)
2. **Phase 2 & 3 Unit Tests (`backend/test_providers.py`):**
   - `requested_mode` / `effective_mode` / `fallback_used` matrix (explicitly verifying `fallback_used=false` for requested `rule_based`).
   - Rejection of unrelated real quotes (e.g., claim `"Payment integration"` paired with real quote `"Build a website"` is **rejected and dropped**, not downgraded).
   - Bounded HTTP timeout, cancellation, retry limits, and semaphore saturation fallback.
   - Safe `X-Forwarded-For` handling with/without `BRIEFREADY_TRUSTED_PROXIES`.
   - Zero secret leakage in `/api/health`, responses, or logs.
3. **Opt-In Live OpenAI Test:** Gated strictly behind `RUN_LIVE_OPENAI_TESTS=1`.
4. **Frontend E2E (`npx playwright test`):** Verify honest `EngineBadge` display and v2.2 regression coverage.
