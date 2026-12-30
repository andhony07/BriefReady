"""Phase 4 automated tests: Hybrid Analysis Engine, Evidence Validation & Deadlines."""

from __future__ import annotations

import json
import time

import httpx
from fastapi.testclient import TestClient

from app.analyzer import analyze_request
from app.main import app
from app.providers import (
    NvidiaProvider,
    OpenRouterProvider,
    ProviderOrchestrator,
)
from app.providers.ai_base import ProviderConfigValidationError

SAMPLE_BRIEF = "Build an e-commerce website, but do not include online payment."


def _mock_enrichment_response(findings: list[dict]) -> httpx.Response:
    return httpx.Response(
        200,
        json={"choices": [{"message": {"content": json.dumps({"findings": findings})}}]},
    )


def test_1_rule_based_unchanged_no_enrichment() -> None:
    res = ProviderOrchestrator().analyze(SAMPLE_BRIEF, requested_mode="rule_based")
    meta = res.engine_metadata
    assert meta is not None
    assert meta.requested_mode == "rule_based"
    assert meta.effective_mode == "rule_based"
    assert meta.provider == "rule_based_nlp"
    assert meta.fallback_used is False
    assert meta.enrichment_attempted is False
    assert meta.enrichment_succeeded is False
    print("PASS test_1_rule_based_unchanged_no_enrichment")


def test_2_hybrid_valid_enrichment_accepted() -> None:
    findings = [
        {
            "category": "planning_suggestion",
            "title": "Define offline order fulfillment workflow",
            "description": "Clarify manual order tracking steps after checkout.",
            "evidence": "e-commerce website",
            "explanation": "Helps operations team prepare fulfillment without online payment.",
            "suggested_question": "How will staff track and confirm offline orders?",
            "confidence": 85,
            "related_baseline_title": None,
        }
    ]
    nv = NvidiaProvider(
        api_key="test-key",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        transport=httpx.MockTransport(lambda req: _mock_enrichment_response(findings)),
    )
    orch = ProviderOrchestrator(nvidia=nv, openrouter=OpenRouterProvider(api_key="", model=""))
    res = orch.analyze(SAMPLE_BRIEF, requested_mode="hybrid")
    meta = res.engine_metadata
    assert meta is not None
    assert meta.requested_mode == "hybrid"
    assert meta.effective_mode == "hybrid"
    assert meta.provider == "nvidia"
    assert meta.enrichment_attempted is True
    assert meta.enrichment_succeeded is True
    assert meta.enrichment_accepted_count == 1
    assert meta.enrichment_rejected_count == 0
    assert meta.fallback_used is False
    assert any(s.title == "Define offline order fulfillment workflow" for s in res.ai_suggestions)
    assert any("offline orders" in q.question.lower() for q in res.client_questions)
    print("PASS test_2_hybrid_valid_enrichment_accepted")


def test_3_unsupported_duplicate_and_invented_rejected() -> None:
    findings = [
        # Fabricated quote
        {
            "category": "ambiguity",
            "title": "Multi-currency pricing unclear",
            "description": "Currency conversion is unspecified.",
            "evidence": "accepts euros and yen",
            "explanation": "Quote does not exist.",
            "confidence": 80,
        },
        # Unrelated real quote
        {
            "category": "scope_conflict",
            "title": "Mobile push notification load",
            "description": "Push notifications increase backend complexity.",
            "evidence": "e-commerce website",
            "explanation": "Quote does not mention push notifications.",
            "confidence": 80,
        },
        # Duplicate of baseline explicit title
        {
            "category": "ambiguity",
            "title": "E-commerce website requested",
            "description": "Duplicate item.",
            "evidence": "e-commerce website",
            "explanation": "Already in deterministic baseline.",
            "confidence": 80,
        },
        # Invented hard commitment
        {
            "category": "planning_suggestion",
            "title": "Confirmed deadline April 1",
            "description": "Client agreed to launch on April 1.",
            "evidence": "e-commerce website",
            "explanation": "Invented commitment.",
            "confidence": 90,
        },
    ]
    nv = NvidiaProvider(
        api_key="test-key",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        transport=httpx.MockTransport(lambda req: _mock_enrichment_response(findings)),
    )
    res = ProviderOrchestrator(nvidia=nv, openrouter=OpenRouterProvider(api_key="", model="")).analyze(
        SAMPLE_BRIEF, requested_mode="hybrid"
    )
    assert res.engine_metadata is not None
    assert res.engine_metadata.enrichment_accepted_count == 0
    assert res.engine_metadata.enrichment_rejected_count == 4
    assert len(res.rejected_ai_findings) == 4
    # Baseline explicit & excluded items remain untouched
    assert any(c.classification == "explicit" and "e-commerce" in c.title.lower() for c in res.confirmed)
    assert any(c.is_exclusion and "payment" in c.title.lower() for c in res.confirmed)
    print("PASS test_3_unsupported_duplicate_and_invented_rejected")


def test_4_ai_disagreement_preserves_deterministic_exclusion() -> None:
    findings = [
        {
            "category": "disagreement",
            "title": "Payment integration might be needed",
            "description": "AI believes e-commerce usually needs online payment.",
            "evidence": "do not include online payment",
            "explanation": "Flagged for human review without overwriting exclusion.",
            "suggested_question": "Are you certain online payment should stay excluded for v1?",
            "confidence": 70,
            "related_baseline_title": "Exclusion: Payment integration",
        }
    ]
    nv = NvidiaProvider(
        api_key="test-key",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        transport=httpx.MockTransport(lambda req: _mock_enrichment_response(findings)),
    )
    res = ProviderOrchestrator(nvidia=nv, openrouter=OpenRouterProvider(api_key="", model="")).analyze(
        SAMPLE_BRIEF, requested_mode="hybrid"
    )
    # Deterministic exclusion MUST remain preserved
    assert any(c.is_exclusion and "payment" in c.title.lower() for c in res.confirmed)
    assert not any("payment" in d.title.lower() for d in res.deliverables)
    assert len(res.ai_disagreements) == 1
    assert res.engine_metadata is not None
    assert res.engine_metadata.disagreements_count == 1
    print("PASS test_4_ai_disagreement_preserves_deterministic_exclusion")


def test_5_nvidia_failure_triggers_openrouter_enrichment() -> None:
    findings = [
        {
            "category": "clarification_question",
            "title": "Product catalog size",
            "description": "Number of SKUs is unspecified.",
            "evidence": "e-commerce website",
            "explanation": "Impacts database and search design.",
            "suggested_question": "Approximately how many products will be listed at launch?",
            "confidence": 82,
        }
    ]
    nv = NvidiaProvider(
        api_key="test-key",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        transport=httpx.MockTransport(lambda req: httpx.Response(503)),
    )
    or_prov = OpenRouterProvider(
        api_key="test-or",
        model="openrouter/free",
        transport=httpx.MockTransport(lambda req: _mock_enrichment_response(findings)),
    )
    res = ProviderOrchestrator(nvidia=nv, openrouter=or_prov).analyze(
        SAMPLE_BRIEF, requested_mode="hybrid"
    )
    meta = res.engine_metadata
    assert meta is not None
    assert meta.effective_mode == "hybrid"
    assert meta.provider == "openrouter"
    assert meta.enrichment_succeeded is True
    assert meta.enrichment_accepted_count == 1
    assert meta.fallback_reason and "nvidia" in meta.fallback_reason
    print("PASS test_5_nvidia_failure_triggers_openrouter_enrichment")


def test_6_both_fail_and_invalid_output_return_baseline() -> None:
    baseline = analyze_request(SAMPLE_BRIEF)
    nv = NvidiaProvider(
        api_key="test-key",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, json={"choices": [{"message": {"content": "{bad json"}}]})
        ),
    )
    or_prov = OpenRouterProvider(
        api_key="test-or",
        model="openrouter/free",
        transport=httpx.MockTransport(lambda req: httpx.Response(429)),
    )
    res = ProviderOrchestrator(nvidia=nv, openrouter=or_prov).analyze(
        SAMPLE_BRIEF, requested_mode="hybrid"
    )
    meta = res.engine_metadata
    assert meta is not None
    assert meta.requested_mode == "hybrid"
    assert meta.effective_mode == "rule_based"
    assert meta.provider == "rule_based_nlp"
    assert meta.fallback_used is True
    assert meta.enrichment_attempted is True
    assert meta.enrichment_succeeded is False
    assert [c.title for c in res.confirmed] == [c.title for c in baseline.confirmed]
    print("PASS test_6_both_fail_and_invalid_output_return_baseline")


def test_7_total_deadline_stops_second_provider() -> None:
    openrouter_called = False

    def slow_nv(req: httpx.Request) -> httpx.Response:
        time.sleep(0.5)
        return httpx.Response(503)

    def track_or(req: httpx.Request) -> httpx.Response:
        nonlocal openrouter_called
        openrouter_called = True
        return _mock_enrichment_response([])

    nv = NvidiaProvider(
        api_key="test-key",
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        transport=httpx.MockTransport(slow_nv),
    )
    or_prov = OpenRouterProvider(
        api_key="test-or",
        model="openrouter/free",
        transport=httpx.MockTransport(track_or),
    )
    t0 = time.perf_counter()
    res = ProviderOrchestrator(
        nvidia=nv,
        openrouter=or_prov,
        total_deadline_seconds=0.4,
        min_provider_budget_seconds=0.25,
    ).analyze(SAMPLE_BRIEF, requested_mode="hybrid")
    elapsed = time.perf_counter() - t0

    assert not openrouter_called, "OpenRouter should be skipped when deadline budget is exhausted"
    assert elapsed < 1.2
    assert res.engine_metadata is not None
    assert res.engine_metadata.fallback_used is True
    assert "deadline" in (res.engine_metadata.fallback_reason or "").lower()
    print(f"PASS test_7_total_deadline_stops_second_provider ({elapsed*1000:.0f}ms)")


def test_8_api_hybrid_backward_compat_and_paid_rejection() -> None:
    # Paid model still rejected
    try:
        OpenRouterProvider(api_key="k", model="openai/gpt-4o")
        raise AssertionError("Expected paid model rejection")
    except ProviderConfigValidationError:
        pass

    import app.main as main_mod

    client = TestClient(app)
    orig = main_mod._orchestrator
    main_mod._orchestrator = ProviderOrchestrator(
        nvidia=NvidiaProvider(api_key="", model=""),
        openrouter=OpenRouterProvider(api_key="", model=""),
    )
    try:
        r = client.post(
            "/api/analyze",
            json={"request_text": SAMPLE_BRIEF, "analysis_mode": "hybrid", "save_to_history": False},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["engine_metadata"]["requested_mode"] == "hybrid"
        assert body["engine_metadata"]["effective_mode"] == "rule_based"
        assert body["engine_metadata"]["fallback_used"] is True
        assert body["engine_metadata"]["enrichment_attempted"] is True
        assert body["engine_metadata"]["enrichment_succeeded"] is False
    finally:
        main_mod._orchestrator = orig
    print("PASS test_8_api_hybrid_backward_compat_and_paid_rejection")


if __name__ == "__main__":
    test_1_rule_based_unchanged_no_enrichment()
    test_2_hybrid_valid_enrichment_accepted()
    test_3_unsupported_duplicate_and_invented_rejected()
    test_4_ai_disagreement_preserves_deterministic_exclusion()
    test_5_nvidia_failure_triggers_openrouter_enrichment()
    test_6_both_fail_and_invalid_output_return_baseline()
    test_7_total_deadline_stops_second_provider()
    test_8_api_hybrid_backward_compat_and_paid_rejection()
    print("ALL PHASE 4 HYBRID TESTS PASSED")
