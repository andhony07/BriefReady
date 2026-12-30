"""Provider protocol and shared contracts for BriefReady 3.0.

Phase 1 introduces the abstraction layer only. OpenAI integration and
EngineMetadata response contracts are intentionally deferred to Phases 2 & 3.
"""

from __future__ import annotations

from typing import Optional, Protocol, runtime_checkable

from ..models import AnalyzeResponse


@runtime_checkable
class AnalysisProvider(Protocol):
    """Contract implemented by every BriefReady analysis provider."""

    name: str
    default_mode: str

    @property
    def is_configured(self) -> bool:
        """Return True if this provider has everything required to run."""
        ...

    def analyze(
        self,
        request_text: str,
        *,
        timeout_seconds: Optional[float] = None,
    ) -> AnalyzeResponse:
        """Analyse a client request and return a validated AnalyzeResponse."""
        ...
