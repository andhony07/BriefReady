# BriefReady 3.0

### From Unclear Briefs to Clear Project Blueprints.

**BriefReady** is an intelligent project planning platform that transforms informal client requests into structured, evidence-linked project briefs, actionable execution roadmaps, prioritised clarification questions, and exportable project documentation.

It combines deterministic rule-based NLP with optional AI enrichment to help developers, agencies, and project teams understand client requirements before development begins.

<p align="center">
  <a href="https://briefready-web-7tu3.onrender.com/"><strong>🚀 Try Live Demo</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/andhony07/BriefReady">GitHub Repository</a>
  &nbsp; · &nbsp;
  <a href="https://briefready-api-smxm.onrender.com/api/health">API Health</a>
</p>

---

## Overview

Client requirements often arrive as informal messages, incomplete documents, or loosely defined project descriptions. Important details can be overlooked, assumptions can become hidden requirements, and unclear expectations can lead to scope disagreements.

BriefReady addresses this problem by converting unstructured requests into an organised project blueprint.

**Input → Analysis → Requirements → Clarification → Project Blueprint → Execution Roadmap**

The platform helps users:

- Understand what the client explicitly requested.
- Identify excluded and missing requirements.
- Separate evidence-backed requirements from inferred tasks.
- Detect potential contradictions and scope tensions.
- Prepare clarification questions before development.
- Organise project execution into structured stages.
- Export project documentation.

---

## Core Features

### 1. Three Analysis Modes

BriefReady supports three analysis strategies.

| Mode | Description |
|---|---|
| `rule_based` | Deterministic NLP analysis without external AI API calls. Default mode. |
| `hybrid` | Runs deterministic analysis first, then enriches findings with compact AI analysis. |
| `ai` | Full AI-generated analysis with strict validation. Experimental with free-tier models. |

**Hybrid provider fallback:**

`NVIDIA NIM → OpenRouter Free → Rule-based NLP`

The deterministic baseline remains the foundation of the analysis pipeline.

### 2. Four-Way Requirement Classification

Requirements are organised into four categories:

- **Explicit:** Directly stated in the original client request.
- **Excluded:** Features or functionality explicitly ruled out.
- **Pending:** Information requiring confirmation.
- **Inferred:** Potential requirements derived from the project context.

Original source wording is preserved as evidence wherever available.

### 3. Negation and Context Analysis

The analysis engine evaluates requirement context, exclusions, and contradictory statements.

Examples include:

- E-commerce without online payment: payment functionality is excluded, while the broader e-commerce scope may need clarification.
- A request for login functionality alongside an explicit instruction not to include login: a contradiction requiring resolution.
- A static website described as having no backend while also requesting backend-dependent functionality: a potential architectural conflict.

### 4. Clarification and Brief Refinement

BriefReady supports structured clarification workflows.

- Prioritised clarification questions.
- Persistent clarification answers in supported database-backed deployments.
- Versioned project brief refinement.
- Preservation of original requests and previous versions.
- Non-destructive refinement.

### 5. Document Upload

Upload and analyse existing project documents.

Supported formats:

- PDF
- DOCX
- TXT

Upload handling includes:

- Drag-and-drop interface.
- Maximum file size of 5 MB.
- File-type validation.
- In-memory text extraction.
- No permanent upload-file storage.

Scanned PDFs without embedded text require OCR, which is not bundled.

### 6. Editable Project Blueprint

Transform analysed requirements into an editable project document.

The seven-section editor includes structured project information and a live Markdown preview.

Supported export formats:

- Markdown (`.md`)
- PDF (`.pdf`)
- DOCX (`.docx`)

### 7. Four-Stage Execution Roadmap

BriefReady organises project execution into four stages:

| Stage | Focus |
|---|---|
| 01 — Discovery & Scope | Understand requirements, constraints, and project boundaries. |
| 02 — UX & Design | Plan user experience, interface structure, and design. |
| 03 — Core Build | Implement the primary application functionality. |
| 04 — QA & Launch | Test, validate, and prepare the project for delivery. |

Tasks include provenance classifications and phase dependencies. Inferred tasks are not automatically treated as confirmed requirements.

### 8. User Interface

- Light and dark themes.
- Responsive layouts.
- Midnight navy sidebar.
- Indigo and violet accent styling.
- Interactive project dashboard.
- Requirements explorer.
- Project brief editor.
- Deliverables checklist.
- Clarification workspace.
- Project roadmap.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| NLP | Deterministic rule-based NLP |
| AI Integration | NVIDIA NIM, OpenRouter |
| Data Validation | Pydantic |
| Database | SQLite |
| Testing | Pytest, Playwright |
| Deployment | Render |

---

## System Architecture

```text
                 CLIENT REQUEST
                       |
          Text / PDF / DOCX / TXT
                       |
                       v
               FRONTEND (React)
                       |
                       v
                FASTAPI BACKEND
                       |
                       v
             REQUIREMENT ANALYSIS
                       |
              +--------+--------+
              |                 |
              v                 v
         RULE-BASED NLP     AI ENRICHMENT
          DETERMINISTIC     (OPTIONAL)
              |                 |
              |          NVIDIA NIM
              |                 |
              |          OpenRouter
              |                 |
              +--------+--------+
                       |
                       v
             EVIDENCE VALIDATION
                       |
                       v
            STRUCTURED ANALYSIS
                       |
          +------------+------------+
          |            |            |
          v            v            v
      REQUIREMENTS  CLARIFICATION  ROADMAP
          |            |            |
          +------------+------------+
                       |
                       v
               PROJECT BLUEPRINT
                       |
                       v
                 EXPORT REPORTS
```

---

## Live Demo

**Application:** https://briefready-web-7tu3.onrender.com/

**Backend API:** https://briefready-api-smxm.onrender.com/

**Health endpoint:** https://briefready-api-smxm.onrender.com/api/health

The hosted public demo runs in stateless demo mode.

- Database persistence is disabled.
- History and persistence-dependent operations are restricted.
- Analysis, document processing, and supported exports remain available.
- AI provider availability depends on the configured provider and free-tier service limits.

Render free-tier services may spin down after inactivity, causing a delay on the first request.

---

## Local Installation

### Prerequisites

- Python 3.10+
- Node.js and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/andhony07/BriefReady.git
cd BriefReady
```

### 2. Configure the backend

```bash
cd backend

python -m venv .venv
```

Activate the virtual environment.

**Windows:**

```bash
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Configure environment variables using the provided example configuration and the instructions in `SETUP.md`.

### 3. Start the backend

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Backend API: http://127.0.0.1:8000

### 4. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Frontend: http://127.0.0.1:5173

---

## Environment Configuration

BriefReady supports optional AI provider configuration.

| Variable | Purpose |
|---|---|
| `BRIEFREADY_NVIDIA_API_KEY` | NVIDIA NIM API credentials |
| `BRIEFREADY_NVIDIA_MODEL` | NVIDIA model selection |
| `BRIEFREADY_OPENROUTER_API_KEY` | OpenRouter API credentials |
| `BRIEFREADY_OPENROUTER_MODEL` | OpenRouter model selection |
| `BRIEFREADY_DEMO_MODE` | Enables stateless public demo mode |
| `BRIEFREADY_ALLOWED_ORIGINS` | Configures permitted frontend origins |

See `.env.example` and `SETUP.md` for the complete configuration.

**Security:** Never commit API keys, credentials, or production secrets to GitHub.

---

## Testing

The project includes automated backend, NLP, provider, security, and frontend end-to-end tests.

Run backend tests:

```bash
cd backend
pytest -q
```

Run frontend checks:

```bash
cd frontend
npx tsc --noEmit
npm run build
```

Run Playwright tests:

```bash
cd frontend
npx playwright test
```

The verified project acceptance run included:

- 12 backend regression suites.
- TypeScript validation and production build.
- 9 Playwright end-to-end tests.
- Demo-mode security checks.
- Proxy rate-limit tests.
- Secret scanning and Git diff validation.

---

## Project Documentation

| Document | Description |
|---|---|
| [SETUP.md](SETUP.md) | Installation and environment configuration. |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System architecture, API, database and provider fallback. |
| [TESTING.md](TESTING.md) | Testing instructions and validation coverage. |
| [BRIEFREADY_3_ROADMAP.md](BRIEFREADY_3_ROADMAP.md) | Development roadmap and implementation phases. |
| [BRIEFREADY_3_ARCHITECTURE.md](BRIEFREADY_3_ARCHITECTURE.md) | AI integration and guardrail architecture. |
| [AI_INTEGRATION_PLAN.md](AI_INTEGRATION_PLAN.md) | Evidence validation and AI cost-control strategy. |
| [.env.example](.env.example) | Environment variable template. |

---

## Known Limitations

- Full-schema `ai` mode is experimental with free-tier models. Provider timeouts and malformed structured responses can occur.
- Compact AI enrichment in `hybrid` mode has been more reliable in testing.
- AI provider availability and response times depend on external services and free-tier limits.
- Vite reports a bundle-size warning. The main bundle is approximately 1.55 MB (about 474 KB gzipped), partly due to Recharts, jsPDF, and Framer Motion.
- Scanned or image-only PDFs without embedded text cannot be processed without OCR.
- Public demo mode does not provide persistent project history or multi-user data isolation.

---

## Contributors

- [Andhony Saviyar](https://github.com/andhony07)
- [Anjana](https://github.com/Anjana-vj1)

---

## Future Scope

Potential areas for future development include:

- User authentication and secure multi-user workspaces.
- Persistent cloud-based project history.
- Improved document OCR support.
- More AI provider integrations.
- Advanced project estimation and scheduling.
- Team collaboration and shared project workspaces.
- More comprehensive requirement validation.

---

## License

See the repository for licensing information.

---

<p align="center">
  **BriefReady 3.0**
  <br/>
  From Unclear Briefs to Clear Project Blueprints.
  <br/>
  <a href="https://github.com/andhony07/BriefReady">Explore the Project on GitHub</a>
</p>
