"""Deterministic rule-based NLP provider wrapping BriefReady 2.2 analyzer."""

from __future__ import annotations

from typing import Optional

from ..analyzer import analyze_request
from ..models import AnalyzeResponse


class RuleBasedProvider:
    """Zero-key deterministic baseline provider.

    Delegates directly to `app.analyzer.analyze_request` with zero modification
    to existing classification, evidence, conflict, question, or planning logic.
    """

    name: str = "rule_based_nlp"
    default_mode: str = "rule_based"

    @property
    def is_configured(self) -> bool:
        """The deterministic engine requires no external credentials."""
        return True

    def analyze(
        self,
        request_text: str,
        *,
        timeout_seconds: Optional[float] = None,
    ) -> AnalyzeResponse:
        _ = timeout_seconds  # Local synchronous execution; preserved for interface parity.
        return analyze_request(request_text)
