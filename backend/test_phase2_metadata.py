"""Phase 2 tests: EngineMetadata semantics, mode validation, and v2.2 compatibility."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.analyzer import analyze_request
from app.main import app

client = TestClient(app)


def test_health_backward_compatible_and_honest() -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    # Existing v2.2 keys preserved
    assert body["status"] == "ok"
    assert body["database"] == "sqlite"
    assert body["version"] == "3.0.0"
    engine = body["engine"]
    assert "enabled" in engine
    assert engine["provider"] in ("rule_based_nlp", "nvidia", "openrouter")
    assert engine["mode"] in ("deterministic_baseline", "ai_ready")
    # Phase 4 additive capability fields
    assert engine["default_mode"] == "rule_based"
    assert set(engine["available_modes"]) == {"rule_based", "ai", "hybrid"}
    print("PASS test_health_backward_compatible_and_honest")


def test_default_mode_metadata_semantics() -> None:
    text = "Build a modern website quickly for my business."
    res = client.post("/api/analyze", json={"request_text": text, "save_to_history": False})
    assert res.status_code == 200, res.text
    data = res.json()

    meta = data["engine_metadata"]
    assert meta["requested_mode"] == "rule_based"
    assert meta["effective_mode"] == "rule_based"
    assert meta["provider"] == "rule_based_nlp"
    assert meta["model"] is None
    assert meta["fallback_used"] is False
    assert meta["fallback_reason"] is None
    assert meta["evidence_verified_count"] == sum(1 for c in data["confirmed"] if c["evidence"])
    assert meta["evidence_rejected_count"] == 0
    assert isinstance(meta["latency_ms"], int) and meta["latency_ms"] >= 0
    print("PASS test_default_mode_metadata_semantics")


def test_explicit_rule_based_mode() -> None:
    text = "Build an e-commerce website, but do not include online payment."
    res = client.post(
        "/api/analyze",
        json={"request_text": text, "analysis_mode": "rule_based", "save_to_history": False},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    meta = data.pop("engine_metadata")
    direct = analyze_request(text).model_dump()
    direct.pop("engine_metadata", None)

    assert data == direct
    assert meta["requested_mode"] == "rule_based"
    assert meta["effective_mode"] == "rule_based"
    assert meta["fallback_used"] is False
    print("PASS test_explicit_rule_based_mode")


def test_unsupported_modes_explicitly_rejected() -> None:
    # Phase 4 implements rule_based, ai, and hybrid; unknown modes are rejected with 422.
    res = client.post(
        "/api/analyze",
        json={
            "request_text": "Build a modern website for my business.",
            "analysis_mode": "unsupported_mode",
            "save_to_history": False,
        },
    )
    assert res.status_code == 422, (res.status_code, res.text)
    print("PASS test_unsupported_modes_explicitly_rejected")


def test_invalid_mode_returns_422() -> None:
    res = client.post(
        "/api/analyze",
        json={
            "request_text": "Build a modern website for my business.",
            "analysis_mode": "magic_llm",
            "save_to_history": False,
        },
    )
    assert res.status_code == 422, res.text
    print("PASS test_invalid_mode_returns_422")


if __name__ == "__main__":
    test_health_backward_compatible_and_honest()
    test_default_mode_metadata_semantics()
    test_explicit_rule_based_mode()
    test_unsupported_modes_explicitly_rejected()
    test_invalid_mode_returns_422()
    print("ALL PHASE 2 METADATA TESTS PASSED")
