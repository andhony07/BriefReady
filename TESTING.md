# BriefReady 2.2 — Testing Guide

## 1. Backend Unit & Integration Tests

```bash
cd backend
python test_analyzer.py
```

Covers:
- `/api/health`
- Business website & unclear deadline (`scope_tension`, not `contradiction`)
- Portfolio website with explicit page count & delivery date
- Mobile app missing platform & authentication details
- E-commerce without online payment (`excluded` payment, `pending` payment method, `missing_clarification`, zero payment deliverables, zero contradictions)
- Contradictory requirements (opposing clauses + static/no-backend with stateful features)
- Duplicate requirement counting & conditional wording
- Inferred vs. explicit development tasks & 4-stage roadmap dependencies
- Empty/short input rejection (`422`), valid TXT/DOCX uploads, invalid `.exe` rejection (`400`)

---

## 2. 22-Brief Real-World NLP Validation Suite

```bash
cd backend
python validate_nlp.py
```

Validates 81 assertions across 22 realistic briefs spanning e-commerce, portfolio, mobile apps, booking systems, SaaS, education, contradictions, exclusions, budgets/deadlines, conditionals, and duplicates.

---

## 3. Frontend Type Check & Production Build

```bash
cd frontend
npm run build
```

Runs `tsc` (strict mode) followed by `vite build` to produce `frontend/dist/`.

---

## 4. Playwright End-to-End Tests

With both backend (`127.0.0.1:8000`) and frontend (`127.0.0.1:5173`) running:

```bash
cd frontend
npx playwright test
```

Verifies live (unmocked) integration across:
- Landing page & screenshot capture
- Dashboard & backend health
- Empty input validation & example selector
- Full workflow: analysis → results (zero contradiction on e-commerce/no-payment) → Requirements Explorer → Project Brief Editor & SQLite save → `.md` / `.pdf` / `.docx` downloads → Deliverables Checklist → Client Questions filter → Project Roadmap → History persistence & deletion
- Document upload validation (`.exe` rejected, `.txt` extracted)
- Dark/light theme toggle & mobile viewport screenshot (`390×844`)
