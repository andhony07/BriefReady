"""Security regression tests for BRIEFREADY_DEMO_MODE (Phase 1 Secure Public Demo)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.analyzer import analyze_request
from app.database import init_db, list_analyses
from app.main import app
from app.models import EnrichmentFinding, HybridEnrichmentPayload
from app.providers.orchestrator import ProviderOrchestrator


class _MockAiProvider:
    model = "mock-free:free"
    is_configured = True

    def enrich(self, request_text: str, compact_baseline: dict, *, timeout_seconds: float | None = None):
        return HybridEnrichmentPayload(
            findings=[
                EnrichmentFinding(
                    category="ambiguity",
                    title="Launch date detail needed",
                    description="Quickly does not define a concrete target launch date.",
                    evidence="quickly",
                    explanation="No calendar date is specified.",
                    suggested_question="What exact launch date do you need?",
                    confidence=85,
                )
            ]
        )

    def analyze(self, request_text: str, *, timeout_seconds: float | None = None):
        return analyze_request(request_text)


def test_demo_mode_blocks_all_shared_storage_and_does_not_persist() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "demo_security.db"
        with patch("app.database.DB_PATH", db_path):
            init_db()
            client = TestClient(app)

            # Seed one pre-existing record with demo mode OFF
            with patch.dict(os.environ, {"BRIEFREADY_DEMO_MODE": "false"}, clear=False):
                h_off = client.get("/api/health")
                assert h_off.status_code == 200
                assert h_off.json()["demo_mode"] is False
                assert h_off.json()["persistence_enabled"] is True

                seeded = client.post(
                    "/api/analyze",
                    json={
                        "request_text": "Build a modern website quickly for my business.",
                        "analysis_mode": "rule_based",
                        "save_to_history": True,
                    },
                )
                assert seeded.status_code == 200
                seeded_id = seeded.json()["history_id"]
                seeded_project_id = seeded.json()["project_id"]
                assert seeded_id is not None
                assert len(list_analyses(db_path=db_path)) == 1
                assert client.get("/api/history").status_code == 200

            # Enable explicit public demo mode
            mock_orch = ProviderOrchestrator(
                nvidia=_MockAiProvider(),
                openrouter=_MockAiProvider(),
            )
            with patch.dict(os.environ, {"BRIEFREADY_DEMO_MODE": "true"}, clear=False), patch(
                "app.main._orchestrator", mock_orch
            ):
                # Health honestly reports demo mode
                h_on = client.get("/api/health")
                assert h_on.status_code == 200
                assert h_on.json()["demo_mode"] is True
                assert h_on.json()["persistence_enabled"] is False
                assert h_on.json()["database"] == "disabled_demo_mode"

                # 1-4. Block history list, read, update, delete, clear-all
                assert client.get("/api/history").status_code == 403
                assert client.get(f"/api/history/{seeded_id}").status_code == 403
                assert client.put(
                    f"/api/history/{seeded_id}",
                    json={"project_overview": {"title": "Hijacked"}},
                ).status_code == 403
                assert client.delete(f"/api/history/{seeded_id}").status_code == 403
                assert client.delete("/api/history").status_code == 403

                # 5. Block indirect data leakage endpoints (projects, clarifications, refine)
                assert client.get(f"/api/projects/{seeded_project_id}/versions").status_code == 403
                assert client.get(f"/api/projects/{seeded_project_id}/latest").status_code == 403
                assert client.get(f"/api/analyses/{seeded_id}/clarifications").status_code == 403
                assert client.put(
                    f"/api/analyses/{seeded_id}/clarifications",
                    json={"answers": [{"question_id": "q-1", "answer_text": "Sneaky"}]},
                ).status_code == 403
                assert client.post(
                    f"/api/analyses/{seeded_id}/refine",
                    json={"analysis_mode": "rule_based"},
                ).status_code == 403

                # 6-8. All three analysis modes still work in demo mode WITHOUT persisting
                for mode in ("rule_based", "hybrid", "ai"):
                    r = client.post(
                        "/api/analyze",
                        json={
                            "request_text": "Build a modern website quickly for my business.",
                            "analysis_mode": mode,
                            "save_to_history": True,  # must be ignored in demo mode!
                        },
                    )
                    assert r.status_code == 200, f"{mode} failed: {r.text}"
                    body = r.json()
                    assert body["history_id"] is None, f"{mode} should not persist"
                    assert body["project_id"] is None
                    assert body["parent_analysis_id"] is None
                    assert body["analysis_version"] == 1
                    assert len(body["confirmed"]) >= 1

                # Stateless upload & export still work
                up = client.post(
                    "/api/upload",
                    files={"file": ("brief.txt", b"Build a portfolio website with a contact form.", "text/plain")},
                )
                assert up.status_code == 200
                md = client.post("/api/export/markdown", json={"analysis": body})
                assert md.status_code == 200

            # Confirm seeded record was untouched and zero demo requests were saved
            records_after = list_analyses(db_path=db_path)
            assert len(records_after) == 1
            assert records_after[0]["id"] == seeded_id
            assert records_after[0]["title"] != "Hijacked"

    print("PASS test_demo_mode_blocks_all_shared_storage_and_does_not_persist")


if __name__ == "__main__":
    test_demo_mode_blocks_all_shared_storage_and_does_not_persist()
    print("ALL DEMO MODE SECURITY TESTS PASSED")
