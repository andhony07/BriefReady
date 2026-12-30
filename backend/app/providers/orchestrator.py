"""Multi-provider orchestrator for BriefReady 3.0 (Phases 3 & 4).

Supported modes:
- `rule_based` (default): deterministic NLP only; `fallback_used` is always False.
- `ai`: full AI analysis with NVIDIA NIM → OpenRouter (free) → RuleBasedProvider fallback.
- `hybrid`: deterministic baseline first (authoritative), then compact AI enrichment
  using NVIDIA NIM → OpenRouter (free) → deterministic baseline fallback.

Total request deadline budget prevents sequential provider timeouts from stacking.
"""

from __future__ import annotations

import os
import threading
import time
from typing import Optional

from ..guardrails import apply_guardrails
from ..hybrid_merger import build_compact_baseline, merge_enrichment
from ..models import AnalyzeResponse, EngineMetadata
from .ai_base import ProviderConfigValidationError, ProviderError
from .nvidia_provider import NvidiaProvider
from .openrouter_provider import OpenRouterProvider
from .rule_based import RuleBasedProvider


class ProviderOrchestrator:
    """Routes analysis requests across rule_based, ai, and hybrid modes."""

    def __init__(
        self,
        *,
        rule_based: Optional[RuleBasedProvider] = None,
        nvidia: Optional[NvidiaProvider] = None,
        openrouter: Optional[OpenRouterProvider] = None,
        max_concurrency: Optional[int] = None,
        queue_timeout_seconds: Optional[float] = None,
        total_deadline_seconds: Optional[float] = None,
        min_provider_budget_seconds: Optional[float] = None,
    ) -> None:
        self._rule_based = rule_based or RuleBasedProvider()
        self._nvidia = nvidia
        self._openrouter = openrouter
        self._max_concurrency = (
            max_concurrency
            if max_concurrency is not None
            else max(1, int(os.getenv("BRIEFREADY_LLM_MAX_CONCURRENCY", "4")))
        )
        self._queue_timeout = (
            queue_timeout_seconds
            if queue_timeout_seconds is not None
            else max(0.05, float(os.getenv("BRIEFREADY_LLM_QUEUE_TIMEOUT_SECONDS", "2")))
        )
        self._total_deadline = (
            total_deadline_seconds
            if total_deadline_seconds is not None
            else max(1.0, float(os.getenv("BRIEFREADY_TOTAL_DEADLINE_SECONDS", "35")))
        )
        self._min_budget = (
            min_provider_budget_seconds
            if min_provider_budget_seconds is not None
            else max(0.2, float(os.getenv("BRIEFREADY_MIN_PROVIDER_BUDGET_SECONDS", "2.5")))
        )
        self._semaphore = threading.Semaphore(self._max_concurrency)
        # Always reserve buffer time for deterministic fallback and response serialization
        self._fallback_reserve = min(1.5, max(0.05, self._total_deadline * 0.1))

    def _primary_budget(self, remaining: float, has_secondary: bool) -> float:
        """Compute bounded primary provider timeout without starving secondary failover."""
        usable = max(0.0, remaining - self._fallback_reserve)
        if has_secondary and usable >= self._min_budget * 2:
            return round(usable * 0.55, 2)
        return round(usable, 2)

    def _secondary_budget(self, remaining: float) -> float:
        """Compute bounded secondary provider timeout reserving fallback buffer."""
        return round(max(0.0, remaining - self._fallback_reserve), 2)

    def _get_nvidia(self) -> NvidiaProvider:
        return self._nvidia if self._nvidia is not None else NvidiaProvider()

    def _get_openrouter(self) -> tuple[Optional[OpenRouterProvider], Optional[str]]:
        if self._openrouter is not None:
            return self._openrouter, None
        try:
            return OpenRouterProvider(), None
        except ProviderConfigValidationError as exc:
            return None, str(exc)

    def status_summary(self) -> dict:
        """Return safe, secret-free capability status for GET /api/health."""
        nv = self._get_nvidia()
        or_prov, or_error = self._get_openrouter()
        configured_ai: list[str] = []
        if nv.is_configured:
            configured_ai.append("nvidia")
        if or_prov is not None and or_prov.is_configured:
            configured_ai.append("openrouter")

        primary_name = configured_ai[0] if configured_ai else "rule_based_nlp"
        return {
            "enabled": bool(configured_ai),
            "configured": bool(configured_ai),
            "provider": primary_name,
            "mode": "ai_ready" if configured_ai else "deterministic_baseline",
            "default_mode": "rule_based",
            "available_modes": ["rule_based", "ai", "hybrid"],
            "configured_providers": configured_ai,
            "fallback_chain": ["nvidia", "openrouter", "rule_based_nlp"],
            "total_deadline_seconds": self._total_deadline,
            "config_warning": or_error,
        }

    def analyze(self, request_text: str, *, requested_mode: str = "rule_based") -> AnalyzeResponse:
        """Run analysis under the requested mode and attach accurate EngineMetadata."""
        started = time.perf_counter()
        deadline = time.monotonic() + self._total_deadline

        # 1. Explicit deterministic mode — never calls AI, fallback_used is strictly False
        if requested_mode == "rule_based":
            result = self._rule_based.analyze(request_text)
            elapsed_ms = int(round((time.perf_counter() - started) * 1000))
            verified = sum(1 for item in result.confirmed if item.evidence)
            result.engine_metadata = EngineMetadata(
                requested_mode="rule_based",
                effective_mode="rule_based",
                provider=self._rule_based.name,
                model=None,
                fallback_used=False,
                provider_fallback_used=False,
                fallback_reason=None,
                evidence_verified_count=verified,
                evidence_rejected_count=0,
                latency_ms=elapsed_ms,
                enrichment_attempted=False,
                enrichment_succeeded=False,
                deadline_seconds=None,
            )
            return result

        # Always compute authoritative deterministic baseline first
        baseline = self._rule_based.analyze(request_text)

        if requested_mode == "hybrid":
            return self._run_hybrid(request_text, baseline, started, deadline)

        return self._run_ai(request_text, baseline, started, deadline)

    def _run_hybrid(
        self,
        request_text: str,
        baseline: AnalyzeResponse,
        started: float,
        deadline: float,
    ) -> AnalyzeResponse:
        """Run compact AI enrichment over the authoritative deterministic baseline."""
        compact_baseline = build_compact_baseline(baseline)
        failure_reasons: list[str] = []

        acquired = self._semaphore.acquire(timeout=min(self._queue_timeout, max(0.05, deadline - time.monotonic())))
        if not acquired:
            elapsed_ms = int(round((time.perf_counter() - started) * 1000))
            baseline.engine_metadata = EngineMetadata(
                requested_mode="hybrid",
                effective_mode="rule_based",
                provider=self._rule_based.name,
                model=None,
                fallback_used=True,
                provider_fallback_used=False,
                fallback_reason="AI concurrency limit reached; returned deterministic baseline.",
                evidence_verified_count=sum(1 for item in baseline.confirmed if item.evidence),
                evidence_rejected_count=0,
                latency_ms=elapsed_ms,
                enrichment_attempted=True,
                enrichment_succeeded=False,
                deadline_seconds=self._total_deadline,
            )
            return baseline

        try:
            # Primary: NVIDIA NIM compact enrichment
            nv = self._get_nvidia()
            or_prov, or_error = self._get_openrouter()
            has_secondary = bool(or_prov is not None and or_prov.is_configured and not or_error)
            remaining = deadline - time.monotonic()
            nv_budget = self._primary_budget(remaining, has_secondary=has_secondary)
            if nv.is_configured and nv_budget >= self._min_budget:
                try:
                    enrichment = nv.enrich(
                        request_text,
                        compact_baseline,
                        timeout_seconds=nv_budget,
                    )
                    merged = merge_enrichment(baseline, enrichment, request_text)
                    elapsed_ms = int(round((time.perf_counter() - started) * 1000))
                    merged.response.engine_metadata = EngineMetadata(
                        requested_mode="hybrid",
                        effective_mode="hybrid",
                        provider="nvidia",
                        model=nv.model,
                        fallback_used=False,
                        provider_fallback_used=False,
                        fallback_reason=None,
                        evidence_verified_count=sum(1 for i in baseline.confirmed if i.evidence) + merged.accepted_count,
                        evidence_rejected_count=merged.rejected_count,
                        latency_ms=elapsed_ms,
                        enrichment_attempted=True,
                        enrichment_succeeded=True,
                        enrichment_accepted_count=merged.accepted_count,
                        enrichment_rejected_count=merged.rejected_count,
                        disagreements_count=merged.disagreements_count,
                        deadline_seconds=self._total_deadline,
                    )
                    return merged.response
                except ProviderError as exc:
                    failure_reasons.append(f"nvidia: {exc}")
            elif not nv.is_configured:
                failure_reasons.append("nvidia: not configured")
            else:
                failure_reasons.append("nvidia: skipped (insufficient deadline budget)")

            # Secondary: OpenRouter free-only compact enrichment
            remaining = deadline - time.monotonic()
            or_budget = self._secondary_budget(remaining)
            if or_error:
                failure_reasons.append(f"openrouter: {or_error}")
            elif or_prov is not None and or_prov.is_configured:
                if or_budget < self._min_budget:
                    failure_reasons.append(
                        f"openrouter: skipped (only {max(0.0, or_budget):.2f}s usable budget left in total deadline)"
                    )
                else:
                    try:
                        enrichment = or_prov.enrich(
                            request_text,
                            compact_baseline,
                            timeout_seconds=or_budget,
                        )
                        merged = merge_enrichment(baseline, enrichment, request_text)
                        elapsed_ms = int(round((time.perf_counter() - started) * 1000))
                        merged.response.engine_metadata = EngineMetadata(
                            requested_mode="hybrid",
                            effective_mode="hybrid",
                            provider="openrouter",
                            model=or_prov.model,
                            fallback_used=False,
                            provider_fallback_used=True,
                            fallback_reason=f"Provider fallback: primary provider failed ({failure_reasons[0]}). Secondary provider openrouter succeeded.",
                            evidence_verified_count=sum(1 for i in baseline.confirmed if i.evidence) + merged.accepted_count,
                            evidence_rejected_count=merged.rejected_count,
                            latency_ms=elapsed_ms,
                            enrichment_attempted=True,
                            enrichment_succeeded=True,
                            enrichment_accepted_count=merged.accepted_count,
                            enrichment_rejected_count=merged.rejected_count,
                            disagreements_count=merged.disagreements_count,
                            deadline_seconds=self._total_deadline,
                        )
                        return merged.response
                    except ProviderError as exc:
                        failure_reasons.append(f"openrouter: {exc}")
            else:
                failure_reasons.append("openrouter: not configured")
        finally:
            self._semaphore.release()

        # Final deterministic baseline fallback
        elapsed_ms = int(round((time.perf_counter() - started) * 1000))
        baseline.engine_metadata = EngineMetadata(
            requested_mode="hybrid",
            effective_mode="rule_based",
            provider=self._rule_based.name,
            model=None,
            fallback_used=True,
            provider_fallback_used=False,
            fallback_reason="Mode fallback to deterministic baseline: " + (" | ".join(failure_reasons) or "AI enrichment unavailable."),
            evidence_verified_count=sum(1 for item in baseline.confirmed if item.evidence),
            evidence_rejected_count=0,
            latency_ms=elapsed_ms,
            enrichment_attempted=True,
            enrichment_succeeded=False,
            enrichment_accepted_count=0,
            enrichment_rejected_count=0,
            disagreements_count=0,
            deadline_seconds=self._total_deadline,
        )
        return baseline

    def _run_ai(
        self,
        request_text: str,
        baseline: AnalyzeResponse,
        started: float,
        deadline: float,
    ) -> AnalyzeResponse:
        """Full AI analysis mode preserving Phase 3 fallback chain with deadline budget."""
        failure_reasons: list[str] = []

        acquired = self._semaphore.acquire(timeout=min(self._queue_timeout, max(0.05, deadline - time.monotonic())))
        if not acquired:
            elapsed_ms = int(round((time.perf_counter() - started) * 1000))
            baseline.engine_metadata = EngineMetadata(
                requested_mode="ai",
                effective_mode="rule_based",
                provider=self._rule_based.name,
                model=None,
                fallback_used=True,
                provider_fallback_used=False,
                fallback_reason="AI concurrency limit reached; fell back to deterministic NLP.",
                evidence_verified_count=sum(1 for item in baseline.confirmed if item.evidence),
                evidence_rejected_count=0,
                latency_ms=elapsed_ms,
                deadline_seconds=self._total_deadline,
            )
            return baseline

        try:
            # Primary AI provider: NVIDIA NIM
            nv = self._get_nvidia()
            or_prov, or_error = self._get_openrouter()
            has_secondary = bool(or_prov is not None and or_prov.is_configured and not or_error)
            remaining = deadline - time.monotonic()
            nv_budget = self._primary_budget(remaining, has_secondary=has_secondary)
            if nv.is_configured and nv_budget >= self._min_budget:
                try:
                    raw = nv.analyze(request_text, timeout_seconds=nv_budget)
                    report = apply_guardrails(raw, request_text, baseline)
                    elapsed_ms = int(round((time.perf_counter() - started) * 1000))
                    report.response.engine_metadata = EngineMetadata(
                        requested_mode="ai",
                        effective_mode="ai",
                        provider="nvidia",
                        model=nv.model,
                        fallback_used=False,
                        provider_fallback_used=False,
                        fallback_reason=None,
                        evidence_verified_count=report.evidence_verified_count,
                        evidence_rejected_count=report.evidence_rejected_count,
                        latency_ms=elapsed_ms,
                        deadline_seconds=self._total_deadline,
                    )
                    return report.response
                except ProviderError as exc:
                    failure_reasons.append(f"nvidia: {exc}")
            elif not nv.is_configured:
                failure_reasons.append("nvidia: not configured")
            else:
                failure_reasons.append("nvidia: skipped (insufficient deadline budget)")

            # Secondary AI provider: OpenRouter (strictly free models only)
            remaining = deadline - time.monotonic()
            or_budget = self._secondary_budget(remaining)
            if or_error:
                failure_reasons.append(f"openrouter: {or_error}")
            elif or_prov is not None and or_prov.is_configured:
                if or_budget < self._min_budget:
                    failure_reasons.append(
                        f"openrouter: skipped (only {max(0.0, or_budget):.2f}s usable budget left in total deadline)"
                    )
                else:
                    try:
                        raw = or_prov.analyze(request_text, timeout_seconds=or_budget)
                        report = apply_guardrails(raw, request_text, baseline)
                        elapsed_ms = int(round((time.perf_counter() - started) * 1000))
                        report.response.engine_metadata = EngineMetadata(
                            requested_mode="ai",
                            effective_mode="ai",
                            provider="openrouter",
                            model=or_prov.model,
                            fallback_used=False,
                            provider_fallback_used=True,
                            fallback_reason=f"Provider fallback: primary provider failed ({failure_reasons[0]}). Secondary provider openrouter succeeded.",
                            evidence_verified_count=report.evidence_verified_count,
                            evidence_rejected_count=report.evidence_rejected_count,
                            latency_ms=elapsed_ms,
                            deadline_seconds=self._total_deadline,
                        )
                        return report.response
                    except ProviderError as exc:
                        failure_reasons.append(f"openrouter: {exc}")
            else:
                failure_reasons.append("openrouter: not configured")
        finally:
            self._semaphore.release()

        # Final deterministic fallback
        elapsed_ms = int(round((time.perf_counter() - started) * 1000))
        baseline.engine_metadata = EngineMetadata(
            requested_mode="ai",
            effective_mode="rule_based",
            provider=self._rule_based.name,
            model=None,
            fallback_used=True,
            provider_fallback_used=False,
            fallback_reason="Mode fallback to deterministic NLP: " + (" | ".join(failure_reasons) or "AI providers unavailable."),
            evidence_verified_count=sum(1 for item in baseline.confirmed if item.evidence),
            evidence_rejected_count=0,
            latency_ms=elapsed_ms,
            deadline_seconds=self._total_deadline,
        )
        return baseline
