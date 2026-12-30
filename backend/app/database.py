"""SQLite persistence layer for BriefReady 3.0 (Phase 5).

Supports:
- Safe versioned migrations via `app.migrations.run_migrations`.
- Structured queryable metadata columns alongside `payload_json`.
- Project versioning and parent-child refinement lineage.
- Persistent client clarification questions & editable answers.
- Parameterized queries, foreign keys, explicit transactions, and clean connection closing.
"""

from __future__ import annotations

import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from .migrations import get_schema_version, run_migrations

DB_PATH = Path(
    os.getenv("BRIEFREADY_DB_PATH", str(Path(__file__).resolve().parent.parent / "briefready.db"))
)


@contextmanager
def _get_connection(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    target = db_path or DB_PATH
    conn = sqlite3.connect(str(target), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> list[int]:
    """Ensure SQLite schema is migrated to the latest version."""
    with _get_connection(db_path) as conn:
        return run_migrations(conn)


def current_schema_version(db_path: Optional[Path] = None) -> int:
    with _get_connection(db_path) as conn:
        return get_schema_version(conn)


def save_analysis(
    payload: dict[str, Any],
    source_filename: Optional[str] = None,
    *,
    project_id: Optional[str] = None,
    parent_analysis_id: Optional[str] = None,
    original_request_override: Optional[str] = None,
    refined_input: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> str:
    """Persist an analysis response and seed its clarification questions transactionally."""
    init_db(db_path)
    record_id = payload.get("history_id") or str(uuid.uuid4())
    proj_id = project_id or payload.get("project_id") or record_id
    now = datetime.now(timezone.utc).isoformat()

    summary = payload.get("summary", {})
    overview = payload.get("project_overview", {})
    meta = payload.get("engine_metadata") or {}

    original_request = original_request_override or payload.get("original_request", "")
    preview = original_request[:180].strip()

    requested_mode = str(meta.get("requested_mode") or "rule_based")
    effective_mode = str(meta.get("effective_mode") or "rule_based")
    provider_name = str(meta.get("provider") or "rule_based_nlp")
    fallback_used = 1 if meta.get("fallback_used") else 0
    enrichment_attempted = 1 if meta.get("enrichment_attempted") else 0
    enrichment_succeeded = 1 if meta.get("enrichment_succeeded") else 0

    with _get_connection(db_path) as conn:
        conn.execute("BEGIN")
        try:
            row = conn.execute(
                "SELECT MAX(analysis_version) FROM analyses WHERE project_id = ?",
                (proj_id,),
            ).fetchone()
            next_version = (int(row[0]) + 1) if row and row[0] is not None else 1

            payload["history_id"] = record_id
            payload["project_id"] = proj_id
            payload["parent_analysis_id"] = parent_analysis_id
            payload["analysis_version"] = next_version
            payload["original_request"] = original_request
            if refined_input is not None:
                payload["refined_input"] = refined_input
            if source_filename:
                payload["source_filename"] = source_filename

            conn.execute(
                """
                INSERT INTO analyses (
                    id, project_id, parent_analysis_id, analysis_version,
                    created_at, updated_at, title, project_type, request_preview,
                    source_filename, clarity_score, confirmed_count, unclear_count,
                    missing_count, requested_mode, effective_mode, provider_name,
                    fallback_used, enrichment_attempted, enrichment_succeeded,
                    original_request, refined_input, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    proj_id,
                    parent_analysis_id,
                    next_version,
                    now,
                    now,
                    overview.get("title", "Project Brief"),
                    overview.get("project_type", "Project"),
                    preview,
                    source_filename,
                    int(summary.get("clarity_score", 0)),
                    int(summary.get("confirmed_count", 0)),
                    int(summary.get("unclear_count", 0)),
                    int(summary.get("missing_count", 0)),
                    requested_mode,
                    effective_mode,
                    provider_name,
                    fallback_used,
                    enrichment_attempted,
                    enrichment_succeeded,
                    original_request,
                    refined_input,
                    json.dumps(payload),
                ),
            )

            # Seed persistent clarification questions for this analysis version
            for q in payload.get("client_questions", []):
                q_id = str(q.get("id") or "")
                q_text = str(q.get("question") or "").strip()
                if not q_id or not q_text:
                    continue
                conn.execute(
                    """
                    INSERT OR IGNORE INTO clarifications (
                        id, analysis_id, project_id, question_id, question_text,
                        category, priority, rationale, answer_text, is_answered,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, 0, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        record_id,
                        proj_id,
                        q_id,
                        q_text,
                        str(q.get("category") or "Scope"),
                        str(q.get("priority") or "medium"),
                        str(q.get("rationale") or ""),
                        now,
                        now,
                    ),
                )

            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return record_id


def _row_to_history_item(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "project_id": row["project_id"] or row["id"],
        "parent_analysis_id": row["parent_analysis_id"],
        "analysis_version": int(row["analysis_version"] or 1),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "title": row["title"],
        "project_type": row["project_type"],
        "request_preview": row["request_preview"],
        "source_filename": row["source_filename"],
        "clarity_score": int(row["clarity_score"]),
        "confirmed_count": int(row["confirmed_count"]),
        "unclear_count": int(row["unclear_count"]),
        "missing_count": int(row["missing_count"]),
        "requested_mode": row["requested_mode"] or "rule_based",
        "effective_mode": row["effective_mode"] or "rule_based",
        "provider_name": row["provider_name"] or "rule_based_nlp",
        "fallback_used": bool(row["fallback_used"]),
        "enrichment_attempted": bool(row["enrichment_attempted"]),
        "enrichment_succeeded": bool(row["enrichment_succeeded"]),
    }


_HISTORY_SELECT = """
    SELECT id, project_id, parent_analysis_id, analysis_version,
           created_at, updated_at, title, project_type, request_preview,
           source_filename, clarity_score, confirmed_count, unclear_count,
           missing_count, requested_mode, effective_mode, provider_name,
           fallback_used, enrichment_attempted, enrichment_succeeded
    FROM analyses
"""


def list_analyses(
    limit: int = 50,
    search: Optional[str] = None,
    *,
    db_path: Optional[Path] = None,
) -> list[dict[str, Any]]:
    """Return compact metadata records ordered newest first."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        if search and search.strip():
            q = f"%{search.strip()}%"
            rows = conn.execute(
                f"{_HISTORY_SELECT} WHERE title LIKE ? OR request_preview LIKE ? OR project_type LIKE ? ORDER BY created_at DESC LIMIT ?",
                (q, q, q, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                f"{_HISTORY_SELECT} ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [_row_to_history_item(row) for row in rows]


def list_project_versions(
    project_id: str,
    *,
    db_path: Optional[Path] = None,
) -> list[dict[str, Any]]:
    """Return all saved versions belonging to a project ordered oldest to newest."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        rows = conn.execute(
            f"{_HISTORY_SELECT} WHERE project_id = ? ORDER BY analysis_version ASC, created_at ASC",
            (project_id,),
        ).fetchall()
    return [_row_to_history_item(row) for row in rows]


def get_latest_project_analysis(
    project_id: str,
    *,
    db_path: Optional[Path] = None,
) -> Optional[dict[str, Any]]:
    """Return the latest full analysis payload for a project."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id FROM analyses
            WHERE project_id = ?
            ORDER BY analysis_version DESC, created_at DESC
            LIMIT 1
            """,
            (project_id,),
        ).fetchone()
    if not row:
        return None
    return get_analysis(row["id"], db_path=db_path)


def get_analysis(record_id: str, *, db_path: Optional[Path] = None) -> Optional[dict[str, Any]]:
    """Fetch full analysis payload merged with authoritative SQLite metadata."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, project_id, parent_analysis_id, analysis_version,
                   original_request, refined_input, payload_json, created_at, updated_at
            FROM analyses WHERE id = ?
            """,
            (record_id,),
        ).fetchone()
    if not row:
        return None
    data = json.loads(row["payload_json"])
    data["history_id"] = row["id"]
    data["project_id"] = row["project_id"] or row["id"]
    data["parent_analysis_id"] = row["parent_analysis_id"]
    data["analysis_version"] = int(row["analysis_version"] or 1)
    if row["original_request"] is not None:
        data["original_request"] = row["original_request"]
    if row["refined_input"] is not None:
        data["refined_input"] = row["refined_input"]
    data["created_at"] = row["created_at"]
    data["updated_at"] = row["updated_at"]
    return data


def update_analysis(
    record_id: str,
    updates: dict[str, Any],
    *,
    db_path: Optional[Path] = None,
) -> Optional[dict[str, Any]]:
    """Update editable fields (project_overview / deliverables) for a saved analysis."""
    init_db(db_path)
    existing = get_analysis(record_id, db_path=db_path)
    if not existing:
        return None

    if "project_overview" in updates and updates["project_overview"] is not None:
        existing["project_overview"] = updates["project_overview"]
    if "deliverables" in updates and updates["deliverables"] is not None:
        existing["deliverables"] = updates["deliverables"]

    now = datetime.now(timezone.utc).isoformat()
    title = existing.get("project_overview", {}).get("title", "Project Brief")
    with _get_connection(db_path) as conn:
        conn.execute(
            "UPDATE analyses SET updated_at = ?, title = ?, payload_json = ? WHERE id = ?",
            (now, title, json.dumps(existing), record_id),
        )
        conn.commit()
    existing["updated_at"] = now
    return existing


def list_clarifications(
    analysis_id: str,
    *,
    db_path: Optional[Path] = None,
) -> Optional[list[dict[str, Any]]]:
    """List clarification questions & saved answers for an analysis.

    Returns None if `analysis_id` does not exist.
    """
    init_db(db_path)
    with _get_connection(db_path) as conn:
        exists = conn.execute("SELECT 1 FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
        if not exists:
            return None
        rows = conn.execute(
            """
            SELECT id, analysis_id, project_id, question_id, question_text,
                   category, priority, rationale, answer_text, is_answered,
                   created_at, updated_at
            FROM clarifications
            WHERE analysis_id = ?
            ORDER BY CASE priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, question_id ASC
            """,
            (analysis_id,),
        ).fetchall()
    return [
        {
            "id": r["id"],
            "analysis_id": r["analysis_id"],
            "project_id": r["project_id"],
            "question_id": r["question_id"],
            "question_text": r["question_text"],
            "category": r["category"],
            "priority": r["priority"],
            "rationale": r["rationale"],
            "answer_text": r["answer_text"],
            "is_answered": bool(r["is_answered"]),
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }
        for r in rows
    ]


def save_clarification_answers(
    analysis_id: str,
    answers: list[dict[str, Optional[str]]],
    *,
    db_path: Optional[Path] = None,
) -> list[dict[str, Any]]:
    """Persist or update answers for existing clarification questions on an analysis.

    Raises KeyError if `analysis_id` does not exist or any `question_id` is unknown.
    """
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with _get_connection(db_path) as conn:
        exists = conn.execute("SELECT 1 FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
        if not exists:
            raise KeyError(f"Analysis '{analysis_id}' not found.")

        known_rows = conn.execute(
            "SELECT question_id FROM clarifications WHERE analysis_id = ?",
            (analysis_id,),
        ).fetchall()
        known_ids = {r["question_id"] for r in known_rows}

        conn.execute("BEGIN")
        try:
            for entry in answers:
                q_id = str(entry.get("question_id") or "").strip()
                if q_id not in known_ids:
                    raise KeyError(f"Clarification question '{q_id}' not found for analysis '{analysis_id}'.")
                raw_answer = entry.get("answer_text")
                cleaned = raw_answer.strip() if isinstance(raw_answer, str) else ""
                is_answered = 1 if cleaned else 0
                conn.execute(
                    """
                    UPDATE clarifications
                    SET answer_text = ?, is_answered = ?, updated_at = ?
                    WHERE analysis_id = ? AND question_id = ?
                    """,
                    (cleaned or None, is_answered, now, analysis_id, q_id),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    result = list_clarifications(analysis_id, db_path=db_path)
    return result or []


def _stable_clarification_key(item: dict[str, Any]) -> str:
    """Derive a stable key across analysis versions where positional q-1 IDs may shift."""
    category = str(item.get("category") or "").strip().lower()
    question_text = " ".join(str(item.get("question_text") or "").strip().lower().split())
    if question_text:
        return f"{category}::{question_text}"
    return f"id::{str(item.get('question_id') or '').strip().lower()}"


def list_lineage_clarifications(
    analysis_id: str,
    *,
    db_path: Optional[Path] = None,
) -> list[dict[str, Any]]:
    """Return merged answered clarifications across the full ancestor lineage (oldest -> newest).

    - Walks `parent_analysis_id` upward safely (handles missing/deleted ancestors and cycles).
    - Merges answers by stable canonical question key so positional IDs (`q-1`, `q-2`) never collide.
    - Latest non-empty answer wins for the same question; unrelated earlier answers are preserved.
    - Never mutates historical analysis or clarification rows.
    """
    init_db(db_path)
    lineage_ids: list[str] = []
    visited: set[str] = set()
    current_id: Optional[str] = analysis_id

    with _get_connection(db_path) as conn:
        while current_id and current_id not in visited:
            visited.add(current_id)
            row = conn.execute(
                "SELECT id, parent_analysis_id FROM analyses WHERE id = ?",
                (current_id,),
            ).fetchone()
            if not row:
                # Missing or deleted ancestor — stop gracefully without failing refinement
                break
            lineage_ids.append(row["id"])
            current_id = row["parent_analysis_id"]

    # Process from oldest ancestor to immediate parent so newer non-empty answers win
    merged: dict[str, dict[str, Any]] = {}
    for aid in reversed(lineage_ids):
        items = list_clarifications(aid, db_path=db_path) or []
        for item in items:
            raw_answer = item.get("answer_text")
            answer_text = raw_answer.strip() if isinstance(raw_answer, str) else ""
            if not item.get("is_answered") or not answer_text:
                continue
            key = _stable_clarification_key(item)
            entry = dict(item)
            entry["answer_text"] = answer_text
            entry["stable_key"] = key
            merged[key] = entry

    return list(merged.values())


def delete_analysis(record_id: str, *, db_path: Optional[Path] = None) -> bool:
    """Delete a single analysis record and its cascaded clarifications."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM analyses WHERE id = ?", (record_id,))
        conn.commit()
        return cur.rowcount > 0


def clear_all_analyses(*, db_path: Optional[Path] = None) -> int:
    """Delete all stored analyses and return the count removed."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM analyses")
        conn.commit()
        return cur.rowcount
