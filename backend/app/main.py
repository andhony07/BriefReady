"""FastAPI entry point for the BriefReady 2.0 backend."""

from __future__ import annotations

import ipaddress
import os
import re
import threading
import time
from collections import deque
from typing import Optional

from .config import load_environment

load_environment()

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from .providers import ProviderOrchestrator
from .database import (
    clear_all_analyses,
    delete_analysis,
    get_analysis,
    get_latest_project_analysis,
    init_db,
    list_analyses,
    list_clarifications,
    list_lineage_clarifications,
    list_project_versions,
    save_analysis,
    save_clarification_answers,
    update_analysis,
)
from .document_parser import (
    MAX_UPLOAD_BYTES,
    DocumentExtractionError,
    extract_text_from_upload,
)
from .export_service import build_docx_report, build_markdown_report
from .models import (
    AnalyzeRequest,
    AnalyzeResponse,
    ClarificationAnswersRequest,
    EngineMetadata,
    ExportPayload,
    HistoryListItem,
    HistoryUpdateRequest,
    RefineAnalysisRequest,
    SampleExample,
    UploadExtractResponse,
)
from .planning import optional_llm_status

app = FastAPI(
    title="BriefReady 3.0 API",
    description="Intelligent project planning platform API — deterministic NLP baseline, optional free-tier AI/hybrid enrichment, document extraction, versioned SQLite persistence, and multi-format exports.",
    version="3.0.0",
)

_default_origins = (
    "http://localhost:5173,"
    "http://127.0.0.1:5173,"
    "http://localhost:4173,"
    "http://127.0.0.1:4173"
)
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("BRIEFREADY_ALLOWED_ORIGINS", _default_origins).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Apply baseline security headers to all API responses."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


def _safe_filename_slug(raw_title: str, default: str = "briefready-brief") -> str:
    """Strictly sanitize export filenames to prevent header injection or path traversal."""
    cleaned = re.sub(r"[^a-z0-9-]+", "-", raw_title.lower()).strip("-")
    return (cleaned[:64] if cleaned else default)


def is_demo_mode() -> bool:
    """Return True when explicit public demo mode is enabled (stateless, no shared history)."""
    return os.getenv("BRIEFREADY_DEMO_MODE", "false").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def _require_persistence_enabled() -> None:
    """Block all shared SQLite history/project/clarification endpoints in demo mode."""
    if is_demo_mode():
        raise HTTPException(
            status_code=403,
            detail=(
                "Shared history and saved records are disabled in public demo mode. "
                "Analyses run in memory for your current session and are not stored."
            ),
        )


@app.on_event("startup")
def on_startup() -> None:
    if not is_demo_mode():
        init_db()


SAMPLE_EXAMPLES: list[SampleExample] = [
    SampleExample(
        id="business-website",
        label="Vague Business Website",
        category="Website",
        request_text="Build a modern website quickly for my business.",
    ),
    SampleExample(
        id="portfolio-dated",
        label="Portfolio with Deadline",
        category="Portfolio",
        request_text="Create a three-page portfolio website with a contact form. Deliver it by February 15.",
    ),
    SampleExample(
        id="mobile-payments",
        label="Mobile App + Payments",
        category="Mobile App",
        request_text="Develop a simple mobile application with login and payment functionality.",
    ),
    SampleExample(
        id="ecommerce-exclusion",
        label="E-commerce (No Payment)",
        category="E-commerce",
        request_text="Build an e-commerce website, but do not include online payment.",
    ),
    SampleExample(
        id="minimal-request",
        label="Minimal Request",
        category="Website",
        request_text="Create a website.",
    ),
    SampleExample(
        id="conditional-saas",
        label="Conditional SaaS Brief",
        category="Web App",
        request_text="Build a web application dashboard for small businesses with user login, search, and analytics. Maybe add chat later if budget allows.",
    ),
]


_orchestrator = ProviderOrchestrator()
_rate_lock = threading.Lock()
_ip_hits: dict[str, deque[float]] = {}
_global_hits: deque[float] = deque()


def _parse_ip(raw: str) -> Optional[str]:
    """Validate and normalize an IPv4/IPv6 address string."""
    candidate = raw.strip()
    if not candidate:
        return None
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def _client_ip(request: Request) -> str:
    """Return trusted client IP without trusting spoofed leftmost X-Forwarded-For values.

    Trust model (explicit opt-in only):
    - If `peer_ip` is in `BRIEFREADY_TRUSTED_PROXIES`, OR `BRIEFREADY_TRUSTED_PROXY_HOPS > 0`
      (for managed platforms like Render where proxy IPs are dynamic), parse
      `X-Forwarded-For` from the RIGHT using `hop_count = max(1, trusted_hops)`.
    - Always ignore leftmost client-spoofable entries and validate IP syntax.
    - When neither option is configured, return the direct TCP peer IP unchanged.
    """
    peer_ip = request.client.host if request.client else "unknown"
    trusted = {
        ip.strip()
        for ip in os.getenv("BRIEFREADY_TRUSTED_PROXIES", "").split(",")
        if ip.strip()
    }
    raw_hops = os.getenv("BRIEFREADY_TRUSTED_PROXY_HOPS", "0").strip()
    try:
        trusted_hops = max(0, int(raw_hops))
    except ValueError:
        trusted_hops = 0

    if peer_ip in trusted or trusted_hops > 0:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            hops = [part.strip() for part in forwarded.split(",") if part.strip()]
            pick_index = max(1, trusted_hops)
            if len(hops) >= pick_index:
                parsed = _parse_ip(hops[-pick_index])
                if parsed:
                    return parsed
    return peer_ip


def _enforce_ai_rate_limit(request: Request) -> None:
    """Sliding-window per-IP and global rate limits for AI analysis calls."""
    now = time.monotonic()
    window = 60.0
    per_ip_limit = max(1, int(os.getenv("BRIEFREADY_RATE_LIMIT_PER_MIN", "15")))
    global_limit = max(1, int(os.getenv("BRIEFREADY_GLOBAL_AI_LIMIT_PER_MIN", "60")))
    ip = _client_ip(request)

    with _rate_lock:
        while _global_hits and now - _global_hits[0] > window:
            _global_hits.popleft()
        if len(_global_hits) >= global_limit:
            raise HTTPException(
                status_code=429,
                detail="Global AI analysis rate limit exceeded. Please try again shortly.",
                headers={"Retry-After": "60"},
            )

        bucket = _ip_hits.setdefault(ip, deque())
        while bucket and now - bucket[0] > window:
            bucket.popleft()
        if len(bucket) >= per_ip_limit:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded for AI analysis. Please wait a minute and retry.",
                headers={"Retry-After": "60"},
            )

        bucket.append(now)
        _global_hits.append(now)


@app.get("/api/health")
def health_check() -> dict:
    """Health probe reporting database and honest server-side engine capabilities."""
    engine = _orchestrator.status_summary()
    demo_mode = is_demo_mode()
    return {
        "status": "ok",
        "service": "BriefReady 3.0 API",
        "version": "3.0.0",
        "database": "disabled_demo_mode" if demo_mode else "sqlite",
        "demo_mode": demo_mode,
        "persistence_enabled": not demo_mode,
        "engine": engine,
    }


@app.get("/api/examples", response_model=list[SampleExample])
def get_examples() -> list[SampleExample]:
    """Return preset example requests that users can analyse through the live API."""
    return SAMPLE_EXAMPLES


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze_endpoint(payload: AnalyzeRequest, request: Request) -> AnalyzeResponse:
    """Analyse an informal client project request and optionally persist it to SQLite.

    Supports `rule_based` (default), `ai` (full AI with fallback), and
    `hybrid` (deterministic baseline + compact validated AI enrichment).
    """
    if payload.analysis_mode in ("ai", "hybrid"):
        _enforce_ai_rate_limit(request)

    try:
        result = _orchestrator.analyze(
            payload.request_text,
            requested_mode=payload.analysis_mode,
        )
        if payload.source_filename:
            result.source_filename = payload.source_filename
        if payload.save_to_history and not is_demo_mode():
            dumped = result.model_dump()
            history_id = save_analysis(dumped, source_filename=payload.source_filename)
            result.history_id = history_id
            result.project_id = dumped.get("project_id")
            result.parent_analysis_id = dumped.get("parent_analysis_id")
            result.analysis_version = int(dumped.get("analysis_version") or 1)
        elif is_demo_mode():
            result.history_id = None
            result.project_id = None
            result.parent_analysis_id = None
            result.analysis_version = 1
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while analysing the project request.",
        ) from exc


@app.post("/api/upload", response_model=UploadExtractResponse)
async def upload_document(file: UploadFile = File(...)) -> UploadExtractResponse:
    """Extract text in memory from PDF, DOCX, or TXT files without persisting uploads."""
    try:
        # Read at most MAX_UPLOAD_BYTES + 1 byte to prevent memory exhaustion on oversized files
        raw_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(raw_bytes) > MAX_UPLOAD_BYTES:
            raise DocumentExtractionError(
                "File is too large. Maximum supported size is 5 MB."
            )
        safe_name = os.path.basename(file.filename or "document")
        extracted_text, file_type = extract_text_from_upload(safe_name, raw_bytes)
        return UploadExtractResponse(
            filename=safe_name,
            file_type=file_type,
            character_count=len(extracted_text),
            word_count=len(extracted_text.split()),
            extracted_text=extracted_text,
        )
    except DocumentExtractionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Failed to process the uploaded document.",
        ) from exc


@app.get("/api/history", response_model=list[HistoryListItem], dependencies=[Depends(_require_persistence_enabled)])
def list_history(
    limit: int = Query(default=50, ge=1, le=200),
    search: Optional[str] = Query(default=None),
) -> list[HistoryListItem]:
    """List saved analyses from SQLite ordered newest first."""
    return [HistoryListItem(**row) for row in list_analyses(limit=limit, search=search)]


@app.get("/api/history/{record_id}", dependencies=[Depends(_require_persistence_enabled)])
def get_history_item(record_id: str) -> dict:
    """Fetch a complete saved analysis by ID."""
    record = get_analysis(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return record


@app.put("/api/history/{record_id}", dependencies=[Depends(_require_persistence_enabled)])
def update_history_item(record_id: str, payload: HistoryUpdateRequest) -> dict:
    """Persist edits to a saved project brief or deliverables checklist."""
    updated = update_analysis(record_id, payload.model_dump(exclude_none=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return updated


@app.delete("/api/history/{record_id}", dependencies=[Depends(_require_persistence_enabled)])
def delete_history_item(record_id: str) -> dict:
    """Delete a single analysis record from SQLite."""
    deleted = delete_analysis(record_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return {"deleted": True, "id": record_id}


@app.delete("/api/history", dependencies=[Depends(_require_persistence_enabled)])
def clear_history() -> dict:
    """Clear all saved analyses from SQLite."""
    count = clear_all_analyses()
    return {"cleared": True, "removed_count": count}


# ---------------------------------------------------------------------------
# Phase 5: Versioning, Clarifications & Brief Refinement Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/projects/{project_id}/versions", response_model=list[HistoryListItem], dependencies=[Depends(_require_persistence_enabled)])
def get_project_versions(project_id: str) -> list[HistoryListItem]:
    """Retrieve all analysis versions for a project ordered oldest to newest."""
    versions = list_project_versions(project_id)
    if not versions:
        raise HTTPException(status_code=404, detail="Project not found.")
    return [HistoryListItem(**row) for row in versions]


@app.get("/api/projects/{project_id}/latest", dependencies=[Depends(_require_persistence_enabled)])
def get_project_latest(project_id: str) -> dict:
    """Retrieve the latest refined analysis version for a project."""
    record = get_latest_project_analysis(project_id)
    if not record:
        raise HTTPException(status_code=404, detail="Project not found.")
    return record


@app.get("/api/analyses/{analysis_id}/clarifications", dependencies=[Depends(_require_persistence_enabled)])
def get_analysis_clarifications(analysis_id: str) -> dict:
    """Return persistent clarification questions and answered/unanswered counts."""
    items = list_clarifications(analysis_id)
    if items is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    answered = sum(1 for i in items if i["is_answered"])
    return {
        "analysis_id": analysis_id,
        "total_count": len(items),
        "answered_count": answered,
        "unanswered_count": len(items) - answered,
        "clarifications": items,
    }


@app.put("/api/analyses/{analysis_id}/clarifications", dependencies=[Depends(_require_persistence_enabled)])
def update_analysis_clarifications(analysis_id: str, payload: ClarificationAnswersRequest) -> dict:
    """Save or update clarification answers for an analysis."""
    try:
        updated = save_clarification_answers(
            analysis_id,
            [a.model_dump() for a in payload.answers],
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    answered = sum(1 for i in updated if i["is_answered"])
    return {
        "analysis_id": analysis_id,
        "total_count": len(updated),
        "answered_count": answered,
        "unanswered_count": len(updated) - answered,
        "clarifications": updated,
    }


@app.post("/api/analyses/{analysis_id}/refine", response_model=AnalyzeResponse, dependencies=[Depends(_require_persistence_enabled)])
def refine_analysis(
    analysis_id: str,
    payload: RefineAnalysisRequest,
    request: Request,
) -> AnalyzeResponse:
    """Create a NEW analysis version combining preserved original brief + answered clarifications."""
    parent = get_analysis(analysis_id)
    if not parent:
        raise HTTPException(status_code=404, detail="Parent analysis not found.")

    if payload.answers:
        try:
            save_clarification_answers(
                analysis_id,
                [a.model_dump() for a in payload.answers],
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    answered_items = list_lineage_clarifications(analysis_id)
    if not answered_items:
        raise HTTPException(
            status_code=422,
            detail="Please provide at least one clarification answer before refining the brief.",
        )

    if payload.analysis_mode in ("ai", "hybrid"):
        _enforce_ai_rate_limit(request)

    original_request = str(parent.get("original_request") or "").strip()
    clarification_lines = [
        f"Clarification ({c['category']}): {c['answer_text'].strip()}"
        for c in answered_items
    ]
    refined_input = f"{original_request}\n\nClient clarifications:\n" + "\n".join(clarification_lines)

    result = _orchestrator.analyze(
        refined_input,
        requested_mode=payload.analysis_mode,
    )
    result.source_filename = parent.get("source_filename")

    dumped = result.model_dump()
    new_id = save_analysis(
        dumped,
        source_filename=parent.get("source_filename"),
        project_id=parent.get("project_id") or analysis_id,
        parent_analysis_id=analysis_id,
        original_request_override=original_request,
        refined_input=refined_input,
    )

    result.history_id = new_id
    result.project_id = dumped.get("project_id")
    result.parent_analysis_id = analysis_id
    result.analysis_version = int(dumped.get("analysis_version") or 1)
    result.original_request = original_request
    result.refined_input = refined_input
    return result


@app.post("/api/export/markdown")
def export_markdown(payload: ExportPayload) -> Response:
    """Export an analysis payload as a formatted Markdown file."""
    md = build_markdown_report(payload.analysis)
    title = str(payload.analysis.get("project_overview", {}).get("title", "briefready-brief"))
    slug = _safe_filename_slug(title)
    return Response(
        content=md.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{slug}.md"'},
    )


@app.post("/api/export/docx")
def export_docx(payload: ExportPayload) -> Response:
    """Export an analysis payload as a structured DOCX Word document."""
    try:
        docx_bytes = build_docx_report(payload.analysis)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Failed to generate DOCX export.") from exc
    title = str(payload.analysis.get("project_overview", {}).get("title", "briefready-brief"))
    slug = _safe_filename_slug(title)
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{slug}.docx"'},
    )
