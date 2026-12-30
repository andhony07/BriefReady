"""Phase 7 post-release acceptance defect regression tests (isolated temp DB)."""

from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.analyzer import analyze_request
from app.database import init_db
from app.main import app
from app.models import EnrichmentFinding, HybridEnrichmentPayload
from app.providers.ai_base import ProviderError
from app.providers.orchestrator import ProviderOrchestrator


ORIGINAL_BRIEF = (
    "E-commerce website for handmade products. "
    "Registration, login, product browsing, search, filtering, shopping cart, orders and admin dashboard. "
    "Modern and mobile-friendly. "
    "Budget $5,000. "
    "Delivery within 30 days."
)

PAGE_COUNT_ANSWER = (
    "11 pages: Home, Shop, Product Details, Shopping Cart, Checkout, Login, "
    "Registration, Customer Account, About Us, Contact Us, Admin Dashboard."
)
AUDIENCE_ANSWER = "Adults aged 18–45 interested in handmade, unique and custom products."
STYLE_ANSWER = (
    "Modern minimalist design, clean layout, neutral backgrounds, elegant typography, "
    "attractive product photography and responsive mobile, tablet and desktop design."
)
CONTENT_ANSWER = (
    "The client provides the logo, product images, product descriptions and other required content."
)


def _find_question_id(clarifications: list[dict], keyword: str) -> str:
    kw = keyword.lower()
    for c in clarifications:
        if kw in c["question_text"].lower() or kw in c["category"].lower():
            return c["question_id"]
    raise AssertionError(f"Could not find clarification question matching '{keyword}' in {clarifications}")


def test_1_manual_v1_v2_v3_refinement_and_no_fabricated_simple() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_acceptance.db"
        with patch("app.database.DB_PATH", db_path):
            init_db()
            client = TestClient(app)

            # V1: Original brief
            r1 = client.post(
                "/api/analyze",
                json={"request_text": ORIGINAL_BRIEF, "analysis_mode": "rule_based", "save_to_history": True},
            )
            assert r1.status_code == 200, r1.text
            v1 = r1.json()
            v1_id = v1["history_id"]
            assert v1["analysis_version"] == 1

            # V1 -> save content provider clarification & refine to V2
            cl1 = client.get(f"/api/analyses/{v1_id}/clarifications").json()["clarifications"]
            q_content = _find_question_id(cl1, "content")
            put1 = client.put(
                f"/api/analyses/{v1_id}/clarifications",
                json={"answers": [{"question_id": q_content, "answer_text": CONTENT_ANSWER}]},
            )
            assert put1.status_code == 200
            assert put1.json()["answered_count"] == 1

            r2 = client.post(
                f"/api/analyses/{v1_id}/refine",
                json={"analysis_mode": "rule_based"},
            )
            assert r2.status_code == 200, r2.text
            v2 = r2.json()
            v2_id = v2["history_id"]
            assert v2["analysis_version"] == 2
            assert v2["original_request"] == ORIGINAL_BRIEF
            assert CONTENT_ANSWER in v2["refined_input"]

            # Verify V2 confirmed content responsibility
            v2_confirmed_titles = [i["title"].lower() for i in v2["confirmed"]]
            assert any("content responsibility" in t for t in v2_confirmed_titles), v2_confirmed_titles
            v2_missing_titles = [i["title"].lower() for i in v2["missing"]]
            assert not any("content provider" in t for t in v2_missing_titles), v2_missing_titles

            # V2 -> save 3 clarification answers (pages, audience, visual style) & content again -> refine to V3
            cl2 = client.get(f"/api/analyses/{v2_id}/clarifications").json()["clarifications"]
            q_pages = _find_question_id(cl2, "page")
            q_aud = _find_question_id(cl2, "audience")
            q_style = _find_question_id(cl2, "modern")
            put2 = client.put(
                f"/api/analyses/{v2_id}/clarifications",
                json={
                    "answers": [
                        {"question_id": q_pages, "answer_text": PAGE_COUNT_ANSWER},
                        {"question_id": q_aud, "answer_text": AUDIENCE_ANSWER},
                        {"question_id": q_style, "answer_text": STYLE_ANSWER},
                    ]
                },
            )
            assert put2.status_code == 200
            assert put2.json()["answered_count"] == 3

            # Verify persisted answers survive GET
            cl2_after = client.get(f"/api/analyses/{v2_id}/clarifications").json()
            assert cl2_after["answered_count"] == 3

            r3 = client.post(
                f"/api/analyses/{v2_id}/refine",
                json={"analysis_mode": "rule_based"},
            )
            assert r3.status_code == 200, r3.text
            v3 = r3.json()
            assert v3["analysis_version"] == 3
            assert v3["original_request"] == ORIGINAL_BRIEF
            assert PAGE_COUNT_ANSWER in v3["refined_input"]
            assert AUDIENCE_ANSWER in v3["refined_input"]
            assert STYLE_ANSWER in v3["refined_input"]

            v3_confirmed = v3["confirmed"]
            v3_confirmed_titles = [i["title"].lower() for i in v3_confirmed]
            v3_missing_titles = [i["title"].lower() for i in v3["missing"]]

            # All 11 pages, target audience, and content responsibility confirmed (not missing)
            assert any("11" in i["title"] or "11" in i["evidence"] for i in v3_confirmed if "page" in i["category"] or "page" in i["title"].lower()), v3_confirmed_titles
            assert any("target audience" in t for t in v3_confirmed_titles), v3_confirmed_titles
            assert not any("target audience" in t for t in v3_missing_titles), v3_missing_titles

            # Direct content+audience+pages analysis check
            full_combined = f"{ORIGINAL_BRIEF}\n{CONTENT_ANSWER}\n{PAGE_COUNT_ANSWER}\n{AUDIENCE_ANSWER}\n{STYLE_ANSWER}"
            direct = analyze_request(full_combined)
            d_conf = [i.title.lower() for i in direct.confirmed]
            d_miss = [i.title.lower() for i in direct.missing]
            assert any("target audience" in t for t in d_conf), d_conf
            assert any("content responsibility" in t for t in d_conf), d_conf
            assert not any("target audience" in t for t in d_miss), d_miss
            assert not any("content provider" in t for t in d_miss), d_miss

            # No fabricated "simple" evidence anywhere in issues/conflicts
            for conflict in v3.get("conflicts", []):
                assert "simple" not in conflict["title"].lower(), conflict
                assert "simple" not in conflict["evidence"].lower(), conflict

            # Previous versions V1 & V2 remain accessible and unchanged
            v1_fetched = client.get(f"/api/history/{v1_id}").json()
            v2_fetched = client.get(f"/api/history/{v2_id}").json()
            assert v1_fetched["original_request"] == ORIGINAL_BRIEF
            assert v1_fetched["analysis_version"] == 1
            assert v2_fetched["analysis_version"] == 2
            versions = client.get(f"/api/projects/{v1['project_id']}/versions").json()
            assert [v["analysis_version"] for v in versions] == [1, 2, 3]

    print("PASS test_1_manual_v1_v2_v3_refinement_and_no_fabricated_simple")


def test_2_scope_tension_uses_actual_matched_word() -> None:
    # "minimal design" must NOT trigger a scope-reduction tension
    res_design = analyze_request(
        "Build a web app with login, payment integration, and admin panel. Modern minimal design."
    )
    assert not any("wording vs. multi-feature" in c.title.lower() for c in res_design.conflicts), res_design.conflicts

    # "basic" must quote "basic", NOT hardcoded "simple"
    res_basic = analyze_request(
        "Build a basic web app with login, payment integration, and admin panel."
    )
    matches = [c for c in res_basic.conflicts if "wording vs. multi-feature" in c.title.lower()]
    assert len(matches) == 1
    assert "basic" in matches[0].title.lower()
    assert "basic" in matches[0].evidence.lower()
    assert "simple" not in matches[0].title.lower()
    assert "simple" not in matches[0].evidence.lower()

    # Actual "simple" still works properly
    res_simple = analyze_request(
        "Build a simple mobile app with login and payment functionality."
    )
    simple_matches = [c for c in res_simple.conflicts if "wording vs. multi-feature" in c.title.lower()]
    assert len(simple_matches) == 1 and "simple" in simple_matches[0].evidence.lower()
    print("PASS test_2_scope_tension_uses_actual_matched_word")


class _BudgetRecordingStub:
    def __init__(self, *, model: str, fail_msg: str | None = None, sleep_s: float = 0.0, configured: bool = True):
        self.model = model
        self.is_configured = configured
        self._fail_msg = fail_msg
        self._sleep_s = sleep_s
        self.received_timeouts: list[float | None] = []
        self.calls = 0

    def enrich(self, request_text: str, compact_baseline: dict, *, timeout_seconds: float | None = None):
        self.calls += 1
        self.received_timeouts.append(timeout_seconds)
        if self._sleep_s:
            time.sleep(self._sleep_s)
        if self._fail_msg:
            raise ProviderError(self._fail_msg)
        return HybridEnrichmentPayload(
            findings=[
                EnrichmentFinding(
                    category="ambiguity",
                    title="Launch date confirmation",
                    description="Confirm exact launch date for delivery.",
                    evidence="quickly",
                    explanation="Quickly is not a measurable date.",
                    suggested_question="What exact launch date do you need?",
                    confidence=85,
                )
            ]
        )

    def analyze(self, request_text: str, *, timeout_seconds: float | None = None):
        return self.enrich(request_text, {}, timeout_seconds=timeout_seconds)


def test_3_hybrid_deadline_budget_and_failover() -> None:
    brief = "Build a modern website quickly for my business."

    # A. Primary receives capped share (NOT entire 35s) when secondary is configured
    nv_ok = _BudgetRecordingStub(model="nv-test")
    or_ok = _BudgetRecordingStub(model="openrouter/free")
    orch_a = ProviderOrchestrator(nvidia=nv_ok, openrouter=or_ok, total_deadline_seconds=35.0, min_provider_budget_seconds=2.5)
    res_a = orch_a.analyze(brief, requested_mode="hybrid")
    assert res_a.engine_metadata.provider == "nvidia"
    assert res_a.engine_metadata.fallback_used is False
    assert res_a.engine_metadata.provider_fallback_used is False
    assert res_a.engine_metadata.enrichment_succeeded is True
    assert nv_ok.received_timeouts[0] is not None and nv_ok.received_timeouts[0] < 22.0, nv_ok.received_timeouts
    assert or_ok.calls == 0

    # B. NVIDIA timeout/failure -> OpenRouter succeeds inside deadline
    nv_fail = _BudgetRecordingStub(model="nv-test", fail_msg="timed out", sleep_s=0.05)
    or_win = _BudgetRecordingStub(model="openrouter/free")
    orch_b = ProviderOrchestrator(nvidia=nv_fail, openrouter=or_win, total_deadline_seconds=10.0, min_provider_budget_seconds=1.0)
    res_b = orch_b.analyze(brief, requested_mode="hybrid")
    assert res_b.engine_metadata.provider == "openrouter"
    assert res_b.engine_metadata.provider_fallback_used is True
    assert res_b.engine_metadata.fallback_used is False
    assert res_b.engine_metadata.enrichment_succeeded is True
    assert or_win.calls == 1
    assert or_win.received_timeouts[0] is not None and or_win.received_timeouts[0] >= 1.0

    # C. NVIDIA eats nearly all budget -> OpenRouter skipped cleanly
    nv_slow = _BudgetRecordingStub(model="nv-test", fail_msg="timed out", sleep_s=0.35)
    or_skip = _BudgetRecordingStub(model="openrouter/free")
    orch_c = ProviderOrchestrator(nvidia=nv_slow, openrouter=or_skip, total_deadline_seconds=0.5, min_provider_budget_seconds=0.25)
    res_c = orch_c.analyze(brief, requested_mode="hybrid")
    assert res_c.engine_metadata.effective_mode == "rule_based"
    assert res_c.engine_metadata.fallback_used is True
    assert res_c.engine_metadata.provider_fallback_used is False
    assert res_c.engine_metadata.enrichment_succeeded is False
    assert or_skip.calls == 0
    assert "skipped" in (res_c.engine_metadata.fallback_reason or "").lower()

    # D. Both providers fail -> deterministic fallback
    nv_d = _BudgetRecordingStub(model="nv-test", fail_msg="err1")
    or_d = _BudgetRecordingStub(model="openrouter/free", fail_msg="err2")
    orch_d = ProviderOrchestrator(nvidia=nv_d, openrouter=or_d, total_deadline_seconds=10.0, min_provider_budget_seconds=1.0)
    res_d = orch_d.analyze(brief, requested_mode="hybrid")
    assert res_d.engine_metadata.effective_mode == "rule_based"
    assert res_d.engine_metadata.provider == "rule_based_nlp"
    assert res_d.engine_metadata.fallback_used is True
    assert res_d.engine_metadata.provider_fallback_used is False
    assert res_d.engine_metadata.enrichment_succeeded is False

    print("PASS test_3_hybrid_deadline_budget_and_failover")


def test_4_cumulative_clarification_inheritance_across_versions() -> None:
    """V1 (pages) -> V2 (audience) -> V3 (content) preserves all 3 answers cumulatively."""
    pages_ans = "11 pages: Home, Shop, Product Details, Cart, Checkout, Login, Register, Account, About, Contact, Admin."
    audience_ans = "Adults aged 18–45 interested in handmade products."
    content_ans = "Client supplies product images and descriptions."

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_lineage.db"
        with patch("app.database.DB_PATH", db_path):
            init_db()
            client = TestClient(app)

            # V1: original brief
            v1 = client.post(
                "/api/analyze",
                json={"request_text": ORIGINAL_BRIEF, "analysis_mode": "rule_based", "save_to_history": True},
            ).json()
            v1_id = v1["history_id"]

            # Answer page count on V1 -> refine to V2
            cl1 = client.get(f"/api/analyses/{v1_id}/clarifications").json()["clarifications"]
            q_pages = _find_question_id(cl1, "page")
            client.put(
                f"/api/analyses/{v1_id}/clarifications",
                json={"answers": [{"question_id": q_pages, "answer_text": pages_ans}]},
            )
            v2 = client.post(f"/api/analyses/{v1_id}/refine", json={"analysis_mode": "rule_based"}).json()
            v2_id = v2["history_id"]
            assert v2["analysis_version"] == 2
            assert pages_ans in v2["refined_input"]

            # Answer target audience on V2 (do NOT re-enter pages!) -> refine to V3
            cl2 = client.get(f"/api/analyses/{v2_id}/clarifications").json()["clarifications"]
            q_aud = _find_question_id(cl2, "audience")
            client.put(
                f"/api/analyses/{v2_id}/clarifications",
                json={"answers": [{"question_id": q_aud, "answer_text": audience_ans}]},
            )
            v3 = client.post(f"/api/analyses/{v2_id}/refine", json={"analysis_mode": "rule_based"}).json()
            v3_id = v3["history_id"]
            assert v3["analysis_version"] == 3
            assert pages_ans in v3["refined_input"], v3["refined_input"]
            assert audience_ans in v3["refined_input"], v3["refined_input"]

            # Answer content responsibility on V3 (do NOT re-enter pages or audience!) -> refine to V4
            cl3 = client.get(f"/api/analyses/{v3_id}/clarifications").json()["clarifications"]
            q_content = _find_question_id(cl3, "content")
            client.put(
                f"/api/analyses/{v3_id}/clarifications",
                json={"answers": [{"question_id": q_content, "answer_text": content_ans}]},
            )
            v4 = client.post(f"/api/analyses/{v3_id}/refine", json={"analysis_mode": "rule_based"}).json()
            v4_id = v4["history_id"]
            assert v4["analysis_version"] == 4

            # All three answers present EXACTLY ONCE (no duplicates)
            refined = v4["refined_input"]
            assert refined.count(pages_ans) == 1, refined
            assert refined.count(audience_ans) == 1, refined
            assert refined.count(content_ans) == 1, refined
            assert v4["original_request"] == ORIGINAL_BRIEF

            # All three requirements confirmed on final refined analysis
            conf_titles = [i["title"].lower() for i in v4["confirmed"]]
            miss_titles = [i["title"].lower() for i in v4["missing"]]
            assert any("11" in i["title"] or "11" in i["evidence"] for i in v4["confirmed"]), conf_titles
            assert any("target audience" in t for t in conf_titles), conf_titles
            assert any("content responsibility" in t for t in conf_titles), conf_titles
            assert not any("target audience" in t for t in miss_titles), miss_titles
            assert not any("content provider" in t for t in miss_titles), miss_titles

            # Historical versions remain immutable and accessible
            v1_db = client.get(f"/api/history/{v1_id}").json()
            v2_db = client.get(f"/api/history/{v2_id}").json()
            v3_db = client.get(f"/api/history/{v3_id}").json()
            v4_db = client.get(f"/api/history/{v4_id}").json()
            assert v1_db["original_request"] == ORIGINAL_BRIEF
            assert v2_db["original_request"] == ORIGINAL_BRIEF
            assert v3_db["original_request"] == ORIGINAL_BRIEF
            assert v4_db["refined_input"].count(pages_ans) == 1
            assert client.get(f"/api/analyses/{v1_id}/clarifications").json()["answered_count"] == 1
            assert client.get(f"/api/analyses/{v2_id}/clarifications").json()["answered_count"] == 1
            assert client.get(f"/api/analyses/{v3_id}/clarifications").json()["answered_count"] == 1

            # Repeated refinement with updated answer for same question uses latest non-empty answer
            updated_content_ans = "Client supplies high-resolution images, copy, and branding."
            client.put(
                f"/api/analyses/{v3_id}/clarifications",
                json={"answers": [{"question_id": q_content, "answer_text": updated_content_ans}]},
            )
            v5 = client.post(f"/api/analyses/{v3_id}/refine", json={"analysis_mode": "rule_based"}).json()
            assert updated_content_ans in v5["refined_input"]
            assert content_ans not in v5["refined_input"]
            assert v5["refined_input"].count(pages_ans) == 1
            assert v5["refined_input"].count(audience_ans) == 1

            # Deleted ancestor handling: refining V3 still succeeds safely even if V1 row is gone
            import sqlite3
            conn = sqlite3.connect(str(db_path))
            try:
                conn.execute("PRAGMA foreign_keys = OFF")
                conn.execute("DELETE FROM analyses WHERE id = ?", (v1_id,))
                conn.commit()
            finally:
                conn.close()
            v6 = client.post(f"/api/analyses/{v3_id}/refine", json={"analysis_mode": "rule_based"}).json()
            assert audience_ans in v6["refined_input"]
            assert updated_content_ans in v6["refined_input"]

    print("PASS test_4_cumulative_clarification_inheritance_across_versions")


if __name__ == "__main__":
    test_1_manual_v1_v2_v3_refinement_and_no_fabricated_simple()
    test_2_scope_tension_uses_actual_matched_word()
    test_3_hybrid_deadline_budget_and_failover()
    test_4_cumulative_clarification_inheritance_across_versions()
    print("ALL PHASE 7 ACCEPTANCE FIX TESTS PASSED")
