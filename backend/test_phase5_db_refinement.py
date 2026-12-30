"""Phase 5 automated test suite: SQLite migrations, versioning, clarifications & brief refinement.

All database tests use isolated temporary SQLite files so the real project
database is never modified or polluted.
"""

from __future__ import annotations

import json
import sqlite3
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

import app.database as db_mod
from app.analyzer import analyze_request
from app.main import app
from app.migrations import get_schema_version, run_migrations


def _temp_db_path(tmpdir: str, name: str = "test.db") -> Path:
    return Path(tmpdir) / name


def _create_legacy_v22_db(db_path: Path) -> str:
    """Create a pre-Phase-5 v2.2 `analyses` table with one existing record."""
    legacy_id = "legacy-record-001"
    legacy_payload = analyze_request("Build a modern website quickly for my business.").model_dump()
    legacy_payload["history_id"] = legacy_id

    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE analyses (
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
    conn.execute(
        """
        INSERT INTO analyses VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            legacy_id,
            "2026-12-01T10:00:00+00:00",
            "2026-12-01T10:00:00+00:00",
            legacy_payload["project_overview"]["title"],
            legacy_payload["project_overview"]["project_type"],
            "Build a modern website quickly for my business.",
            None,
            legacy_payload["summary"]["clarity_score"],
            legacy_payload["summary"]["confirmed_count"],
            legacy_payload["summary"]["unclear_count"],
            legacy_payload["summary"]["missing_count"],
            json.dumps(legacy_payload),
        ),
    )
    conn.commit()
    conn.close()
    return legacy_id


def test_1_to_5_migrations_and_preservation() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        # 1. Fresh DB initialization
        fresh = _temp_db_path(tmp, "fresh.db")
        applied = db_mod.init_db(fresh)
        assert 1 in applied
        assert db_mod.current_schema_version(fresh) == 1

        # 2. Migration from legacy v2.2 schema
        legacy = _temp_db_path(tmp, "legacy.db")
        legacy_id = _create_legacy_v22_db(legacy)
        applied_legacy = db_mod.init_db(legacy)
        assert 1 in applied_legacy

        # 3. Repeated migration execution is safe & idempotent
        again = db_mod.init_db(legacy)
        assert again == []
        assert db_mod.current_schema_version(legacy) == 1

        # 4. Migration failure rollback leaves DB untouched
        def broken_migration(conn: sqlite3.Connection) -> None:
            conn.execute("CREATE TABLE should_not_exist (id TEXT)")
            raise RuntimeError("Simulated migration crash")

        conn = sqlite3.connect(str(legacy))
        try:
            try:
                run_migrations(conn, [(99, "broken_test", broken_migration)])
                raise AssertionError("Expected migration exception")
            except RuntimeError:
                pass
            assert get_schema_version(conn) == 1
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            assert "should_not_exist" not in tables
        finally:
            conn.close()

        # 5. Existing v2.2 record fully preserved & backfilled
        record = db_mod.get_analysis(legacy_id, db_path=legacy)
        assert record is not None
        assert record["project_id"] == legacy_id
        assert record["analysis_version"] == 1
        assert record["original_request"] == "Build a modern website quickly for my business."
    print("PASS test_1_to_5_migrations_and_preservation")


def test_6_to_13_metadata_versioning_and_clarifications() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = _temp_db_path(tmp, "versions.db")
        text = "Build a modern website quickly for my business."
        res1 = analyze_request(text).model_dump()
        res1["engine_metadata"] = {
            "requested_mode": "rule_based",
            "effective_mode": "rule_based",
            "provider": "rule_based_nlp",
            "fallback_used": False,
            "enrichment_attempted": False,
            "enrichment_succeeded": False,
        }
        v1_id = db_mod.save_analysis(res1, db_path=db_path)

        # 6 & 7. Structured metadata & history retrieval
        history = db_mod.list_analyses(db_path=db_path)
        assert len(history) == 1
        assert history[0]["id"] == v1_id
        assert history[0]["requested_mode"] == "rule_based"
        assert history[0]["effective_mode"] == "rule_based"
        assert history[0]["provider_name"] == "rule_based_nlp"
        assert history[0]["fallback_used"] is False
        assert history[0]["analysis_version"] == 1

        # 8 & 9. Version numbering & parent-child relationships
        res2 = analyze_request(f"{text}\nDeliver it by March 15.").model_dump()
        v2_id = db_mod.save_analysis(
            res2,
            project_id=v1_id,
            parent_analysis_id=v1_id,
            original_request_override=text,
            refined_input=f"{text}\nDeliver it by March 15.",
            db_path=db_path,
        )
        versions = db_mod.list_project_versions(v1_id, db_path=db_path)
        assert [v["analysis_version"] for v in versions] == [1, 2]
        assert versions[1]["id"] == v2_id
        assert versions[1]["parent_analysis_id"] == v1_id

        # 10. Clarification questions persisted
        clars = db_mod.list_clarifications(v1_id, db_path=db_path)
        assert clars is not None and len(clars) >= 4
        assert all(not c["is_answered"] for c in clars)

        # 11. Save answer
        first_q = clars[0]["question_id"]
        saved = db_mod.save_clarification_answers(
            v1_id,
            [{"question_id": first_q, "answer_text": "5 pages total."}],
            db_path=db_path,
        )
        q_row = next(c for c in saved if c["question_id"] == first_q)
        assert q_row["is_answered"] is True
        assert q_row["answer_text"] == "5 pages total."

        # 12. Edit saved answer
        edited = db_mod.save_clarification_answers(
            v1_id,
            [{"question_id": first_q, "answer_text": "4 pages: Home, About, Services, Contact."}],
            db_path=db_path,
        )
        q_edited = next(c for c in edited if c["question_id"] == first_q)
        assert "4 pages" in q_edited["answer_text"]

        # 13. Unanswered questions stay unanswered
        unanswered = [c for c in edited if c["question_id"] != first_q]
        assert unanswered and all(not c["is_answered"] and c["answer_text"] is None for c in unanswered)
    print("PASS test_6_to_13_metadata_versioning_and_clarifications")


def test_14_to_20_refinement_api_errors_and_restart_persistence() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = _temp_db_path(tmp, "api_refine.db")
        orig_db_path = db_mod.DB_PATH
        db_mod.DB_PATH = db_path
        client = TestClient(app)

        try:
            original_brief = "Build a modern website quickly for my business."
            # Create v1 via live API
            r1 = client.post("/api/analyze", json={"request_text": original_brief, "save_to_history": True})
            assert r1.status_code == 200, r1.text
            v1 = r1.json()
            v1_id = v1["history_id"]
            proj_id = v1["project_id"]
            assert v1["analysis_version"] == 1
            assert proj_id == v1_id

            # Get clarifications
            rc = client.get(f"/api/analyses/{v1_id}/clarifications")
            assert rc.status_code == 200
            clars = rc.json()["clarifications"]
            delivery_q = next((c for c in clars if "delivery" in c["question_text"].lower()), clars[0])

            # Reject refine with zero answers
            bad_refine = client.post(f"/api/analyses/{v1_id}/refine", json={"analysis_mode": "rule_based"})
            assert bad_refine.status_code == 422

            # 14 & 15 & 16. Refine brief creates v2, preserves original brief & v1
            r2 = client.post(
                f"/api/analyses/{v1_id}/refine",
                json={
                    "analysis_mode": "rule_based",
                    "answers": [
                        {
                            "question_id": delivery_q["question_id"],
                            "answer_text": "Deliver it by April 20 with a contact form and 5 pages.",
                        }
                    ],
                },
            )
            assert r2.status_code == 200, r2.text
            v2 = r2.json()
            assert v2["analysis_version"] == 2
            assert v2["parent_analysis_id"] == v1_id
            assert v2["project_id"] == proj_id
            assert v2["original_request"] == original_brief
            assert "April 20" in (v2["refined_input"] or "")

            # Previous v1 remains unchanged
            v1_after = client.get(f"/api/history/{v1_id}").json()
            assert v1_after["analysis_version"] == 1
            assert v1_after["project_overview"]["delivery_date"] == "To be confirmed."

            # 17. Latest refined analysis retrieval
            latest = client.get(f"/api/projects/{proj_id}/latest").json()
            assert latest["history_id"] == v2["history_id"]
            assert latest["analysis_version"] == 2

            # 18. Invalid project / analysis / question identifiers -> 404
            assert client.get("/api/projects/no-such-proj/versions").status_code == 404
            assert client.get("/api/projects/no-such-proj/latest").status_code == 404
            assert client.get("/api/analyses/no-such-id/clarifications").status_code == 404
            assert client.post("/api/analyses/no-such-id/refine", json={}).status_code == 404
            assert (
                client.put(
                    f"/api/analyses/{v1_id}/clarifications",
                    json={"answers": [{"question_id": "unknown-q", "answer_text": "abc"}]},
                ).status_code
                == 404
            )

            # 19. Duplicate clarification question seed safety & idempotency
            db_mod.init_db(db_path)
            clars_after = db_mod.list_clarifications(v1_id, db_path=db_path) or []
            assert len({c["question_id"] for c in clars_after}) == len(clars_after)

            # 20. Restart persistence check (fresh query from disk)
            versions = client.get(f"/api/projects/{proj_id}/versions").json()
            assert len(versions) == 2
            assert versions[0]["id"] == v1_id
            assert versions[1]["id"] == v2["history_id"]
        finally:
            db_mod.DB_PATH = orig_db_path
    print("PASS test_14_to_20_refinement_api_errors_and_restart_persistence")


if __name__ == "__main__":
    test_1_to_5_migrations_and_preservation()
    test_6_to_13_metadata_versioning_and_clarifications()
    test_14_to_20_refinement_api_errors_and_restart_persistence()
    print("ALL PHASE 5 DATABASE & REFINEMENT TESTS PASSED")
