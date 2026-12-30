"""Phase 1 unit & behavioral-equivalence tests for the BriefReady 3.0 provider layer."""

from __future__ import annotations

from typing import Optional
from fastapi.testclient import TestClient

from app.analyzer import analyze_request
from app.main import app
from app.models import AnalyzeResponse
from app.providers import (
    DEFAULT_ANALYSIS_MODE,
    AnalysisProvider,
    ProviderRegistry,
    RuleBasedProvider,
    get_default_provider,
    get_registry,
)

REPRESENTATIVE_BRIEFS: list[str] = [
    "Build a modern website quickly for my business.",
    "Create a three-page portfolio website with a contact form. Deliver it by February 15.",
    "Develop a simple mobile application with login and payment functionality.",
    "Build an e-commerce website, but do not include online payment.",
    "Build a web application with user login. Do not include user login.",
    "Create a company website with a contact form. Exclude blog, live chat, and analytics.",
    "Create a scalable B2B SaaS web platform with user login, analytics dashboard, and maybe live chat later if budget allows.",
    "Create a 4-page website with a contact form. Also include a contact form on the footer.",
]


def test_default_provider_contract() -> None:
    provider = get_default_provider()
    assert isinstance(provider, AnalysisProvider)
    assert isinstance(provider, RuleBasedProvider)
    assert provider.name == "rule_based_nlp"
    assert provider.default_mode == "rule_based"
    assert provider.is_configured is True
    assert DEFAULT_ANALYSIS_MODE == "rule_based"
    assert "rule_based" in get_registry().list_registered()
    print("PASS test_default_provider_contract")


def test_exact_output_equivalence() -> None:
    provider = RuleBasedProvider()
    for idx, text in enumerate(REPRESENTATIVE_BRIEFS, start=1):
        direct = analyze_request(text).model_dump()
        wrapped = provider.analyze(text).model_dump()
        assert wrapped == direct, f"Output mismatch on brief #{idx}: {text}"
    print(f"PASS test_exact_output_equivalence ({len(REPRESENTATIVE_BRIEFS)} briefs identical)")


def test_registry_extensibility_and_missing_key() -> None:
    class DummyProvider:
        name = "dummy"
        default_mode = "custom"

        @property
        def is_configured(self) -> bool:
            return False

        def analyze(
            self, request_text: str, *, timeout_seconds: Optional[float] = None
        ) -> AnalyzeResponse:
            _ = timeout_seconds
            return analyze_request(request_text)

    reg = ProviderRegistry()
    reg.register("dummy", DummyProvider())
    assert isinstance(reg.get("dummy"), AnalysisProvider)
    assert "dummy" in reg.list_registered()
    assert "rule_based" in reg.list_registered()
    assert "nvidia" in reg.list_registered()
    assert "openrouter" in reg.list_registered()
    assert reg.get_default().name == "rule_based_nlp"

    try:
        reg.get("nonexistent")
        raise AssertionError("Expected KeyError for unregistered provider")
    except KeyError:
        pass
    print("PASS test_registry_extensibility_and_missing_key")


def test_api_compatibility_unchanged() -> None:
    client = TestClient(app)
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["version"] == "3.0.0"

    res = client.post(
        "/api/analyze",
        json={
            "request_text": "Build an e-commerce website, but do not include online payment.",
            "save_to_history": False,
        },
    )
    assert res.status_code == 200, res.text
    api_body = res.json()
    meta = api_body.pop("engine_metadata")
    direct_body = analyze_request(
        "Build an e-commerce website, but do not include online payment."
    ).model_dump()
    direct_body.pop("engine_metadata", None)
    assert api_body == direct_body
    assert meta["requested_mode"] == "rule_based"
    assert meta["effective_mode"] == "rule_based"
    assert meta["fallback_used"] is False
    print("PASS test_api_compatibility_unchanged")


if __name__ == "__main__":
    test_default_provider_contract()
    test_exact_output_equivalence()
    test_registry_extensibility_and_missing_key()
    test_api_compatibility_unchanged()
    print("ALL PHASE 1 PROVIDER TESTS PASSED")
