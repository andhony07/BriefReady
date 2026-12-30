"""Safe, versioned, transaction-guarded SQLite migrations for BriefReady 3.0 (Phase 5).

- Tracks applied migrations in `schema_migrations`.
- Never drops tables or deletes existing BriefReady 2.2 / 3.0 records.
- Safe to execute repeatedly (idempotent).
- Rolls back cleanly on any failure.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Callable


MigrationFn = Callable[[sqlite3.Connection], None]


def _ensure_migrations_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )


def _table_columns(conn: sqlite3.Connection, table_name: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return {row[1] for row in rows}


def _migration_001_phase5_metadata_and_clarifications(conn: sqlite3.Connection) -> None:
    """Add structured metadata columns, versioning indexes, and clarifications table."""
    # Ensure base table exists for fresh databases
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

    existing_cols = _table_columns(conn, "analyses")
    additive_columns = [
        ("project_id", "TEXT"),
        ("parent_analysis_id", "TEXT"),
        ("analysis_version", "INTEGER NOT NULL DEFAULT 1"),
        ("requested_mode", "TEXT NOT NULL DEFAULT 'rule_based'"),
        ("effective_mode", "TEXT NOT NULL DEFAULT 'rule_based'"),
        ("provider_name", "TEXT NOT NULL DEFAULT 'rule_based_nlp'"),
        ("fallback_used", "INTEGER NOT NULL DEFAULT 0"),
        ("enrichment_attempted", "INTEGER NOT NULL DEFAULT 0"),
        ("enrichment_succeeded", "INTEGER NOT NULL DEFAULT 0"),
        ("original_request", "TEXT"),
        ("refined_input", "TEXT"),
    ]
    for col_name, col_def in additive_columns:
        if col_name not in existing_cols:
            conn.execute(f"ALTER TABLE analyses ADD COLUMN {col_name} {col_def}")

    # Non-destructively backfill metadata on pre-existing v2.2 / early 3.0 rows
    rows = conn.execute(
        "SELECT id, payload_json, project_id, original_request FROM analyses"
    ).fetchall()
    for row in rows:
        record_id = row[0]
        payload_raw = row[1]
        proj_id = row[2] or record_id
        orig_req = row[3]

        req_mode = "rule_based"
        eff_mode = "rule_based"
        prov_name = "rule_based_nlp"
        fb_used = 0
        enr_att = 0
        enr_ok = 0

        try:
            payload = json.loads(payload_raw) if payload_raw else {}
            if not orig_req:
                orig_req = payload.get("original_request", "")
            meta = payload.get("engine_metadata") or {}
            if isinstance(meta, dict):
                req_mode = str(meta.get("requested_mode") or "rule_based")
                eff_mode = str(meta.get("effective_mode") or "rule_based")
                prov_name = str(meta.get("provider") or "rule_based_nlp")
                fb_used = 1 if meta.get("fallback_used") else 0
                enr_att = 1 if meta.get("enrichment_attempted") else 0
                enr_ok = 1 if meta.get("enrichment_succeeded") else 0
        except (ValueError, TypeError):
            if orig_req is None:
                orig_req = ""

        conn.execute(
            """
            UPDATE analyses
            SET project_id = COALESCE(project_id, ?),
                analysis_version = COALESCE(analysis_version, 1),
                requested_mode = COALESCE(requested_mode, ?),
                effective_mode = COALESCE(effective_mode, ?),
                provider_name = COALESCE(provider_name, ?),
                fallback_used = ?,
                enrichment_attempted = ?,
                enrichment_succeeded = ?,
                original_request = COALESCE(original_request, ?)
            WHERE id = ?
            """,
            (
                proj_id,
                req_mode,
                eff_mode,
                prov_name,
                fb_used,
                enr_att,
                enr_ok,
                orig_req,
                record_id,
            ),
        )

    # Persistent clarifications table preserving original question text + editable answers
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS clarifications (
            id TEXT PRIMARY KEY,
            analysis_id TEXT NOT NULL,
            project_id TEXT NOT NULL,
            question_id TEXT NOT NULL,
            question_text TEXT NOT NULL,
            category TEXT NOT NULL,
            priority TEXT NOT NULL,
            rationale TEXT NOT NULL,
            answer_text TEXT,
            is_answered INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(analysis_id, question_id),
            FOREIGN KEY(analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
        )
        """
    )

    # Helpful query indexes
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_analyses_project_version ON analyses(project_id, analysis_version)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_analyses_parent ON analyses(parent_analysis_id)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_analyses_created ON analyses(created_at DESC)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_clarifications_analysis ON clarifications(analysis_id)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_clarifications_project ON clarifications(project_id)"
    )


MIGRATIONS: list[tuple[int, str, MigrationFn]] = [
    (1, "001_phase5_metadata_and_clarifications", _migration_001_phase5_metadata_and_clarifications),
]


def get_schema_version(conn: sqlite3.Connection) -> int:
    """Return the highest applied migration version (0 if none applied yet)."""
    _ensure_migrations_table(conn)
    row = conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()
    return int(row[0]) if row and row[0] is not None else 0


def run_migrations(
    conn: sqlite3.Connection,
    migrations: list[tuple[int, str, MigrationFn]] | None = None,
) -> list[int]:
    """Run all unapplied migrations inside explicit transactions.

    Returns the list of newly applied migration version numbers.
    Rolls back immediately and re-raises on failure.
    """
    conn.execute("PRAGMA foreign_keys = ON")
    _ensure_migrations_table(conn)
    conn.commit()

    applied_rows = conn.execute("SELECT version FROM schema_migrations").fetchall()
    applied = {int(r[0]) for r in applied_rows}
    newly_applied: list[int] = []

    migration_list = MIGRATIONS if migrations is None else migrations
    for version, name, fn in sorted(migration_list, key=lambda m: m[0]):
        if version in applied:
            continue
        try:
            conn.execute("BEGIN")
            fn(conn)
            conn.execute(
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                (version, name, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
            newly_applied.append(version)
        except Exception:
            conn.rollback()
            raise

    return newly_applied
