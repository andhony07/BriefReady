# BriefReady 3.0

### From Unclear Briefs to Clear Project Blueprints.

<p align="center">
  <img src="https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black" alt="React">
  <img src="https://img.shields.io/badge/TypeScript-Frontend-3178C6?logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/Python-Backend-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Vite-Build-646CFF?logo=vite&logoColor=white" alt="Vite">
  <img src="https://img.shields.io/badge/Tailwind_CSS-Styling-06B6D4?logo=tailwindcss&logoColor=white" alt="Tailwind CSS">
  <img src="https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Deployment-Render-46E3B7?logo=render&logoColor=black" alt="Render">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Public_Demo-success" alt="Public Demo">
  <img src="https://img.shields.io/badge/Version-3.0-blue" alt="Version 3.0">
  <img src="https://img.shields.io/badge/License-Not_Yet_Declared-lightgrey" alt="License Not Yet Declared">
</p>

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

## Table of Contents

- [Overview](#overview)
- [Screenshots](#screenshots)
- [Core Features](#core-features)
  - [Three Analysis Modes](#1-three-analysis-modes)
  - [Four-Way Requirement Classification](#2-four-way-requirement-classification)
  - [Negation and Context Analysis](#3-negation-and-context-analysis)
  - [Clarification and Brief Refinement](#4-clarification-and-brief-refinement)
  - [Document Upload](#5-document-upload)
  - [Editable Project Blueprint](#6-editable-project-blueprint)
  - [Four-Stage Execution Roadmap](#7-four-stage-execution-roadmap)
  - [User Interface](#8-user-interface)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Live Demo](#live-demo)
- [Local Installation](#local-installation)
- [Environment Configuration](#environment-configuration)
- [Testing](#testing)
- [Project Documentation](#project-documentation)
- [Known Limitations](#known-limitations)
- [Future Scope](#future-scope)
- [Contributors](#contributors)
- [Contributing](#contributing)
- [License](#license)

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

## Screenshots

Explore the BriefReady interface and its main workflows.

### Homepage

*The landing page introduces BriefReady and its project-planning capabilities.*

<p align="center">
  <img src="docs/screenshots/homepage.png" alt="BriefReady Homepage" width="850">
</p>

*Additional homepage details and interface elements.*

<p align="center">
  <img src="docs/screenshots/homepage-details.png" alt="BriefReady Homepage Details" width="850">
</p>

### Dashboard

*The dashboard provides an overview of projects and available workspace features.*

<p align="center">
  <img src="docs/screenshots/dashboard-overview.png" alt="BriefReady Dashboard Overview" width="850">
</p>

*Detailed dashboard interface and project information.*

<p align="center">
  <img src="docs/screenshots/dashboard-details.png" alt="BriefReady Dashboard Details" width="850">
</p>

### Analysis Workspace

*The analysis workspace accepts client requests for structured requirement analysis.*

<p align="center">
  <img src="docs/screenshots/new-analysis.png" alt="BriefReady New Analysis Workspace" width="850">
</p>

*Analysis results display classified requirements and supporting evidence.*

<p align="center">
  <img src="docs/screenshots/analysis-results.png" alt="BriefReady Analysis Results" width="850">
</p>

### Project Roadmap

*The project roadmap organises implementation into structured execution stages.*

<p align="center">
  <img src="docs/screenshots/project-roadmap.png" alt="BriefReady Project Roadmap" width="850">
</p>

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

**Frontend:**

https://briefready-web-7tu3.onrender.com/

**Backend API:**

https://briefready-api-smxm.onrender.com

**Health Endpoint:**

https://briefready-api-smxm.onrender.com/api/health

The public deployment uses demo mode.

### Public Demo Limitations

- Project history is not persistently stored.
- Dashboard history and analytics may be empty.
- Uploaded document contents are processed in memory.
- AI availability depends on configured provider availability and free-tier limits.
- The rule-based analysis mode remains available as the deterministic fallback.

The public demo is designed to allow visitors to explore the analysis and project-planning workflow without relying on persistent storage.

---

## Local Installation

### Prerequisites

- Node.js 18 or later.
- Python 3.10 or later.
- Git.

### 1. Clone the Repository

```bash
git clone https://github.com/andhony07/BriefReady.git
cd BriefReady
```

### 2. Backend Setup

Create and activate a virtual environment.

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

Backend runs at:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
npm install
```

Start the development server:

```bash
npm run dev
```

Open the local frontend URL displayed by Vite, typically:

`http://localhost:5173`

---

## Environment Configuration

Backend environment variables can be configured using a `.env` file or the deployment platform's environment settings.

| Variable | Purpose |
|---|---|
| `BRIEFREADY_ALLOWED_ORIGINS` | Allowed frontend origins for CORS. |
| `BRIEFREADY_NVIDIA_API_KEY` | NVIDIA NIM API key. |
| `BRIEFREADY_NVIDIA_MODEL` | NVIDIA model identifier. |
| `BRIEFREADY_OPENROUTER_API_KEY` | Optional OpenRouter API key. |
| `BRIEFREADY_OPENROUTER_MODEL` | OpenRouter model identifier. |
| `BRIEFREADY_DEMO_MODE` | Enables public demo restrictions. |
| `BRIEFREADY_TRUSTED_PROXY_HOPS` | Trusted reverse-proxy hop configuration. |

Example:

```env
BRIEFREADY_ALLOWED_ORIGINS=http://localhost:5173
BRIEFREADY_DEMO_MODE=false

BRIEFREADY_NVIDIA_API_KEY=your_nvidia_api_key
BRIEFREADY_NVIDIA_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b

BRIEFREADY_OPENROUTER_API_KEY=your_openrouter_api_key
BRIEFREADY_OPENROUTER_MODEL=openrouter/free
```

**Security notes:**

- Never commit API keys or secrets to Git.
- Keep production credentials in the deployment platform's environment settings.
- Do not expose backend API keys in frontend environment variables.
- Use the rule-based mode without external AI credentials when appropriate.

---

## Testing

BriefReady includes backend, frontend, and end-to-end test coverage.

### Backend Tests

```bash
pytest
```

### Frontend TypeScript Check

```bash
npx tsc --noEmit
```

### Frontend Production Build

```bash
npm run build
```

### End-to-End Tests

```bash
npx playwright test
```

---

## Project Documentation

Additional project documentation is available in the repository.

- Deployment configuration: `render.yaml`
- Deployment notes: `RENDER_DEPLOYMENT.md`
- Backend application: `app/`
- Frontend application: `frontend/`
- Test suites: `tests/`
- UI screenshots: `docs/screenshots/`

---

## Known Limitations

- AI-generated findings can vary depending on the selected model and provider.
- Free-tier AI providers may have rate limits, temporary outages, or availability restrictions.
- Inferred requirements are suggestions and should be reviewed before implementation.
- Rule-based NLP cannot understand every possible natural-language expression.
- Scanned PDFs require OCR support, which is not included.
- Public demo mode does not provide persistent project history.

BriefReady is a project-planning and requirements-analysis assistant. Its output should be reviewed by the project team before being treated as an approved specification.

---

## Future Scope

Potential areas for future development include:

- Improved semantic requirement extraction.
- Additional document formats.
- More advanced contradiction detection.
- Enhanced project estimation and prioritisation.
- Team collaboration and shared project workspaces.
- Expanded project management integrations.
- Additional AI provider support.

---

## Contributors

- [Andhony Saviyar](https://github.com/andhony07)
- [Anjana](https://github.com/Anjana-vj1)

---

## Contributing

Contributions, bug reports, and improvement suggestions are welcome.

If you encounter an issue or have an idea for improving BriefReady:

1. Visit the [GitHub repository](https://github.com/andhony07/BriefReady).
2. Open the **Issues** section.
3. Check existing issues to avoid duplicate reports.
4. Create a new issue with a clear description, relevant details, and reproduction steps where applicable.

For code contributions, fork the repository, create a separate branch, make your changes, and submit a pull request describing the proposed improvements.

Please keep contributions focused and avoid including API keys, credentials, or other sensitive information.

---

## License

No specific open-source license has currently been declared for this project.

The project is available for demonstration and evaluation. Until an explicit license is added to the repository, reuse, redistribution, and modification permissions should not be assumed.

Refer to the repository for future licensing updates.

---

<p align="center">
  <strong>BriefReady 3.0</strong><br>
  Turning unclear client requests into structured project blueprints.
</p>
