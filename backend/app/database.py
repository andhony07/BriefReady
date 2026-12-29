"""SQLite persistence layer for BriefReady 2.0 analysis history."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
import os
from pathlib import Path
from typing import Any, Optional

DB_PATH = Path(
    os.getenv("BRIEFREADY_DB_PATH", str(Path(__file__).resolve().parent.parent / "briefready.db"))
)


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the analyses table if it does not already exist."""
    with _get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                title TEXT NOT NULL,
                project_type TEXT NOT NULL,
                request_preview TEXT NOT NULL,
                source_filename TEXT,
                clarity_score INTEGER NOT NULL,
                confirmed_count INTEGER NOT NULL,
                unclear_count INTEGER NOT NULL,
                missing_count INTEGER NOT NULL,
                payload_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_analysis(payload: dict[str, Any], source_filename: Optional[str] = None) -> str:
    """Persist an analysis response and return its unique ID."""
    init_db()
    record_id = payload.get("history_id") or str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    payload["history_id"] = record_id
    if source_filename:
        payload["source_filename"] = source_filename

    summary = payload.get("summary", {})
    overview = payload.get("project_overview", {})
    original_request = payload.get("original_request", "")
    preview = original_request[:180].strip()

    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO analyses (
                id, created_at, updated_at, title, project_type, request_preview,
                source_filename, clarity_score, confirmed_count, unclear_count,
                missing_count, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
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
                json.dumps(payload),
            ),
        )
        conn.commit()
    return record_id


def list_analyses(limit: int = 50, search: Optional[str] = None) -> list[dict[str, Any]]:
    """Return compact metadata records ordered newest first."""
    init_db()
    with _get_connection() as conn:
        if search and search.strip():
            q = f"%{search.strip()}%"
            rows = conn.execute(
                """
                SELECT id, created_at, updated_at, title, project_type, request_preview,
                       source_filename, clarity_score, confirmed_count, unclear_count, missing_count
                FROM analyses
                WHERE title LIKE ? OR request_preview LIKE ? OR project_type LIKE ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (q, q, q, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, created_at, updated_at, title, project_type, request_preview,
                       source_filename, clarity_score, confirmed_count, unclear_count, missing_count
                FROM analyses
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
    return [dict(row) for row in rows]


def get_analysis(record_id: str) -> Optional[dict[str, Any]]:
    """Fetch full analysis payload by ID."""
    init_db()
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT payload_json, created_at, updated_at FROM analyses WHERE id = ?",
            (record_id,),
        ).fetchone()
    if not row:
        return None
    data = json.loads(row["payload_json"])
    data["created_at"] = row["created_at"]
    data["updated_at"] = row["updated_at"]
    return data


def update_analysis(record_id: str, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Update editable fields (project_overview / deliverables) for a saved analysis."""
    init_db()
    existing = get_analysis(record_id)
    if not existing:
        return None

    if "project_overview" in updates and updates["project_overview"] is not None:
        existing["project_overview"] = updates["project_overview"]
    if "deliverables" in updates and updates["deliverables"] is not None:
        existing["deliverables"] = updates["deliverables"]

    now = datetime.now(timezone.utc).isoformat()
    title = existing.get("project_overview", {}).get("title", "Project Brief")
    with _get_connection() as conn:
        conn.execute(
            """
            UPDATE analyses
            SET updated_at = ?, title = ?, payload_json = ?
            WHERE id = ?
            """,
            (now, title, json.dumps(existing), record_id),
        )
        conn.commit()
    existing["updated_at"] = now
    return existing


def delete_analysis(record_id: str) -> bool:
    """Delete a single analysis record by ID."""
    init_db()
    with _get_connection() as conn:
        cur = conn.execute("DELETE FROM analyses WHERE id = ?", (record_id,))
        conn.commit()
        return cur.rowcount > 0


def clear_all_analyses() -> int:
    """Delete all stored analyses and return the count removed."""
    init_db()
    with _get_connection() as conn:
        cur = conn.execute("DELETE FROM analyses")
        conn.commit()
        return cur.rowcount
