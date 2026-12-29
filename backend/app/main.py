"""FastAPI entry point for the BriefReady 2.0 backend."""

from __future__ import annotations

import os
import re
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from .analyzer import analyze_request
from .database import (
    clear_all_analyses,
    delete_analysis,
    get_analysis,
    init_db,
    list_analyses,
    save_analysis,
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
    ExportPayload,
    HistoryListItem,
    HistoryUpdateRequest,
    SampleExample,
    UploadExtractResponse,
)
from .planning import optional_llm_status

app = FastAPI(
    title="BriefReady 2.2 API",
    description="Intelligent project planning platform API — rule-based NLP brief analysis, document extraction, SQLite history, and multi-format exports.",
    version="2.2.0",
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


@app.on_event("startup")
def on_startup() -> None:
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


@app.get("/api/health")
def health_check() -> dict:
    """Health probe reporting database and optional LLM provider status."""
    return {
        "status": "ok",
        "service": "BriefReady 2.2 API",
        "version": "2.2.0",
        "database": "sqlite",
        "engine": optional_llm_status(),
    }


@app.get("/api/examples", response_model=list[SampleExample])
def get_examples() -> list[SampleExample]:
    """Return preset example requests that users can analyse through the live API."""
    return SAMPLE_EXAMPLES


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze_endpoint(payload: AnalyzeRequest) -> AnalyzeResponse:
    """Analyse an informal client project request and optionally persist it to SQLite."""
    try:
        result = analyze_request(payload.request_text)
        if payload.source_filename:
            result.source_filename = payload.source_filename
        if payload.save_to_history:
            dumped = result.model_dump()
            history_id = save_analysis(dumped, source_filename=payload.source_filename)
            result.history_id = history_id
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


@app.get("/api/history", response_model=list[HistoryListItem])
def list_history(
    limit: int = Query(default=50, ge=1, le=200),
    search: Optional[str] = Query(default=None),
) -> list[HistoryListItem]:
    """List saved analyses from SQLite ordered newest first."""
    return [HistoryListItem(**row) for row in list_analyses(limit=limit, search=search)]


@app.get("/api/history/{record_id}")
def get_history_item(record_id: str) -> dict:
    """Fetch a complete saved analysis by ID."""
    record = get_analysis(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return record


@app.put("/api/history/{record_id}")
def update_history_item(record_id: str, payload: HistoryUpdateRequest) -> dict:
    """Persist edits to a saved project brief or deliverables checklist."""
    updated = update_analysis(record_id, payload.model_dump(exclude_none=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return updated


@app.delete("/api/history/{record_id}")
def delete_history_item(record_id: str) -> dict:
    """Delete a single analysis record from SQLite."""
    deleted = delete_analysis(record_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return {"deleted": True, "id": record_id}


@app.delete("/api/history")
def clear_history() -> dict:
    """Clear all saved analyses from SQLite."""
    count = clear_all_analyses()
    return {"cleared": True, "removed_count": count}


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
